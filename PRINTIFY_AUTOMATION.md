# Printify automation helper

This repository now includes a small helper script to automate taking a local image, prepping it for Printify, uploading it, and creating a draft product. It follows the official Printify API documented at <https://developers.printify.com/> and expects a Bearer token (API token or OAuth access token) with the necessary scopes for uploads and product creation.

## Prerequisites

1. Install Python dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Prepare your credentials:
   - For account-level API tokens, generate one in the Printify dashboard and set `PRINTIFY_API_TOKEN`.
   - For OAuth apps, complete the OAuth dance per the official documentation and export the resulting access token as `PRINTIFY_API_TOKEN` (or pass it via `--token`).

3. Create a product configuration file (see [`scripts/printify_config.example.json`](scripts/printify_config.example.json)) that defines blueprint, print provider, variants, target print-area size, and placement for your art.

## Image preparation guidance

The script uses Pillow to normalize your artwork into a high-resolution PNG that Printify accepts:

- Converts the source into `RGBA` and applies an optional solid background to flatten transparency.
- Resizes to the explicit pixel dimensions you provide in the config (e.g., using the print-area width/height from the blueprint documentation). Set `dpi` to at least 300 for apparel-quality prints.
- Saves a temporary PNG that is uploaded to Printify via `POST /v1/uploads/images.json`.

Provide an image with enough resolution to avoid upscaling artifacts. If your art has transparent edges, specify a background color if the print area needs to be opaque.

## Running the automation

```bash
PRINTIFY_API_TOKEN=your_token_here \
python scripts/printify_automation.py path/to/artwork.png path/to/your_config.json
```

Flags:
- `--shop-id` – target a specific shop; otherwise the first shop returned by `GET /v1/shops.json` is used.
- `--dry-run` – prepare the image and build the request body without creating the product.
- `--log-level` – adjust verbosity (`DEBUG`, `INFO`, etc.).

Products created via `POST /v1/shops/{shop_id}/products.json` start in **draft** status by default. Publish them separately once you have reviewed the preview in Printify.

## Payload notes and best practices

- Include only the variants you intend to enable; each variant entry can set `price` and `is_enabled` (see the example config).
- The `print_area.variant_ids` list should cover every variant that shares the same artwork placement. Duplicate the entry if front/back or multiple placements are needed.
- Keep the `scale`, `x`, `y`, and `angle` values aligned with the coordinates from the blueprint print-area documentation so the artwork sits exactly where you expect.
- If you later want the script to publish automatically, chain the Publish Product endpoint after the creation step—this script stops at draft creation to allow manual review.

For deeper customization (multiple print areas, dynamic blueprint lookups, publishing), extend `scripts/printify_automation.py` using the official API reference as your guide.
