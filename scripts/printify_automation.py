"""Printify product creation helper.

This script uploads a prepared image to Printify and creates a draft
product using the uploaded asset. It follows the public Printify API
(endpoints documented at https://developers.printify.com/) and assumes a
Bearer token (personal API token or OAuth access token) is available.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from PIL import Image

API_BASE_URL = "https://api.printify.com/v1"
USER_AGENT = "steadfast-roots-printify-automation/1.0"


@dataclass
class PrintAreaConfig:
    """Configuration describing how the image should be placed."""

    variant_ids: List[int]
    position: str
    width: int
    height: int
    x: float = 0.0
    y: float = 0.0
    scale: float = 1.0
    angle: float = 0.0


@dataclass
class ProductConfig:
    """Product configuration loaded from a JSON file."""

    title: str
    description: str
    blueprint_id: int
    print_provider_id: int
    variants: List[Dict[str, Any]]
    tags: List[str]
    options: List[Dict[str, Any]]
    sku_prefix: Optional[str]
    print_area: PrintAreaConfig
    background: Optional[str]
    dpi: int

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "ProductConfig":
        print_area_data = data["print_area"]
        print_area = PrintAreaConfig(
            variant_ids=print_area_data["variant_ids"],
            position=print_area_data["position"],
            width=print_area_data["image_size"]["width"],
            height=print_area_data["image_size"]["height"],
            x=float(print_area_data.get("x", 0.0)),
            y=float(print_area_data.get("y", 0.0)),
            scale=float(print_area_data.get("scale", 1.0)),
            angle=float(print_area_data.get("angle", 0.0)),
        )

        return ProductConfig(
            title=data["title"],
            description=data.get("description", ""),
            blueprint_id=int(data["blueprint_id"]),
            print_provider_id=int(data["print_provider_id"]),
            variants=data["variants"],
            tags=data.get("tags", []),
            options=data.get("options", []),
            sku_prefix=data.get("sku_prefix"),
            print_area=print_area,
            background=data.get("background"),
            dpi=int(data.get("dpi", 300)),
        )


def build_session(token: str) -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "Authorization": f"Bearer {token}",
            "User-Agent": USER_AGENT,
        }
    )
    return session


def get_shops(session: requests.Session) -> List[Dict[str, Any]]:
    response = session.get(f"{API_BASE_URL}/shops.json")
    response.raise_for_status()
    return response.json()


def pick_shop_id(session: requests.Session, provided_shop_id: Optional[int]) -> int:
    if provided_shop_id:
        return provided_shop_id

    shops = get_shops(session)
    if not shops:
        raise RuntimeError("No shops available for the provided credentials.")

    return int(shops[0]["id"])


def prepare_image(source_path: Path, config: ProductConfig) -> Path:
    """Convert the image to Printify-friendly PNG with target dimensions."""

    with Image.open(source_path) as image:
        image = image.convert("RGBA")

        if config.background:
            canvas = Image.new("RGBA", image.size, config.background)
            image = Image.alpha_composite(canvas, image)

        resized = image.resize((config.print_area.width, config.print_area.height), Image.LANCZOS)

        fd, output_path = tempfile.mkstemp(suffix=".png", prefix="printify-upload-")
        os.close(fd)
        destination = Path(output_path)
        destination.unlink(missing_ok=True)
        base = Image.new("RGBA", resized.size)
        base.paste(resized, (0, 0))
        base.save(destination, format="PNG", dpi=(config.dpi, config.dpi))
        base.close()

    logging.info("Prepared image saved to %s", destination)
    return destination


def upload_image(session: requests.Session, image_path: Path) -> str:
    with open(image_path, "rb") as handle:
        files = {"file": (image_path.name, handle, "image/png")}
        response = session.post(f"{API_BASE_URL}/uploads/images.json", files=files)
    response.raise_for_status()
    payload = response.json()
    image_id = payload.get("id")
    if not image_id:
        raise RuntimeError("Upload response did not include an image id.")
    logging.info("Uploaded image id: %s", image_id)
    return image_id


def build_product_payload(config: ProductConfig, image_id: str) -> Dict[str, Any]:
    placeholder = {
        "position": config.print_area.position,
        "images": [
            {
                "id": image_id,
                "x": config.print_area.x,
                "y": config.print_area.y,
                "scale": config.print_area.scale,
                "angle": config.print_area.angle,
            }
        ],
    }

    payload: Dict[str, Any] = {
        "title": config.title,
        "description": config.description,
        "blueprint_id": config.blueprint_id,
        "print_provider_id": config.print_provider_id,
        "variants": config.variants,
        "print_areas": [
            {
                "variant_ids": config.print_area.variant_ids,
                "placeholders": [placeholder],
            }
        ],
        "tags": config.tags,
        "options": config.options,
    }

    if config.sku_prefix:
        payload["sku_prefix"] = config.sku_prefix

    return payload


def create_product(session: requests.Session, shop_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
    response = session.post(f"{API_BASE_URL}/shops/{shop_id}/products.json", json=payload)
    response.raise_for_status()
    return response.json()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Upload artwork and create a Printify draft product.")
    parser.add_argument("image", type=Path, help="Path to the source image to upload")
    parser.add_argument("config", type=Path, help="Path to the product configuration JSON file")
    parser.add_argument("--shop-id", type=int, default=None, help="Target Printify shop id (falls back to first shop)")
    parser.add_argument(
        "--token",
        default=os.getenv("PRINTIFY_API_TOKEN"),
        help="Bearer token from Printify (API token or OAuth access token)",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print the payload without creating the product")
    parser.add_argument("--log-level", default="INFO", help="Logging level (default: INFO)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    logging.basicConfig(level=args.log_level.upper(), format="%(asctime)s [%(levelname)s] %(message)s")

    if not args.token:
        raise SystemExit("A Printify token is required. Set PRINTIFY_API_TOKEN or use --token.")

    with args.config.open() as config_file:
        config = ProductConfig.from_dict(json.load(config_file))

    session = build_session(args.token)
    shop_id = pick_shop_id(session, args.shop_id)

    prepared_image_path = prepare_image(args.image, config)
    try:
        image_id = upload_image(session, prepared_image_path)
        payload = build_product_payload(config, image_id)
        logging.info("Product payload: %s", json.dumps(payload, indent=2))

        if args.dry_run:
            logging.info("Dry run enabled; skipping product creation.")
            return

        created_product = create_product(session, shop_id, payload)
        logging.info("Created product id %s. Products are created as drafts until explicitly published.", created_product.get("id"))
    finally:
        if prepared_image_path.exists():
            prepared_image_path.unlink()


if __name__ == "__main__":
    main()
