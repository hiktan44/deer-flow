import base64
import os

import requests
from PIL import Image


def validate_image(image_path: str) -> bool:
    """
    Validate if an image file can be opened and is not corrupted.
    
    Args:
        image_path: Path to the image file
        
    Returns:
        True if the image is valid and can be opened, False otherwise
    """
    try:
        with Image.open(image_path) as img:
            img.verify()  # Verify that it's a valid image
        # Re-open to check if it can be fully loaded (verify() may not catch all issues)
        with Image.open(image_path) as img:
            img.load()  # Force load the image data
        return True
    except Exception as e:
        print(f"Warning: Image '{image_path}' is invalid or corrupted: {e}")
        return False


def generate_image(
    prompt_file: str,
    reference_images: list[str],
    output_file: str,
    aspect_ratio: str = "16:9",
) -> str:
    with open(prompt_file, "r") as f:
        prompt = f.read()
    parts = []
    i = 0
    
    # Filter out invalid reference images
    valid_reference_images = []
    for ref_img in reference_images:
        if validate_image(ref_img):
            valid_reference_images.append(ref_img)
        else:
            print(f"Skipping invalid reference image: {ref_img}")
    
    if len(valid_reference_images) < len(reference_images):
        print(f"Note: {len(reference_images) - len(valid_reference_images)} reference image(s) were skipped due to validation failure.")
    
    for reference_image in valid_reference_images:
        i += 1
        with open(reference_image, "rb") as f:
            image_b64 = base64.b64encode(f.read()).decode("utf-8")
        parts.append(
            {
                "inlineData": {
                    "mimeType": "image/jpeg",
                    "data": image_b64,
                }
            }
        )

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return "GEMINI_API_KEY is not set"

    legacy_aliases = {
        "gemini-3-pro-image-preview": "gemini-3-pro-image",
        "gemini-3.1-flash-image": "gemini-nano-banana-2.1",
        "gemini-2.5-flash-image": "gemini-nano-banana-2.1",
    }
    requested_model = os.getenv("GEMINI_IMAGE_MODEL") or "gemini-nano-banana-2.1"
    if requested_model in legacy_aliases:
        primary_model = legacy_aliases[requested_model]
    elif requested_model.startswith("imagen-"):
        primary_model = "gemini-nano-banana-2.1"
    else:
        primary_model = requested_model

    fallback_chain = [primary_model]
    for fallback in ("gemini-nano-banana-2.1", "gemini-3-pro-image", "gemini-3.1-flash-lite-image"):
        if fallback not in fallback_chain:
            fallback_chain.append(fallback)

    payload = {
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {"aspectRatio": aspect_ratio},
        },
        "contents": [{"parts": [*parts, {"text": prompt}]}],
    }

    last_error = None
    for model_id in fallback_chain:
        try:
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent",
                headers={
                    "x-goog-api-key": api_key,
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=120,
            )
            response.raise_for_status()
            data = response.json()
            candidates = data.get("candidates", [])
            resp_parts: list[dict] = candidates[0]["content"]["parts"] if candidates else []
            image_parts = [
                part.get("inlineData") or part.get("inline_data")
                for part in resp_parts
                if (part.get("inlineData") or part.get("inline_data") or {}).get("data")
            ]
            if image_parts:
                base64_image = image_parts[0]["data"]
                with open(output_file, "wb") as f:
                    f.write(base64.b64decode(base64_image))
                return f"Successfully generated image to {output_file} (model={model_id})"
            last_error = f"No image part returned by {model_id}"
        except Exception as exc:
            last_error = f"{model_id}: {exc}"
            print(f"Warning: image generation failed on {model_id} ({exc}); trying fallback")

    raise Exception(f"Failed to generate image: {last_error}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate images using Gemini API")
    parser.add_argument(
        "--prompt-file",
        required=True,
        help="Absolute path to JSON prompt file",
    )
    parser.add_argument(
        "--reference-images",
        nargs="*",
        default=[],
        help="Absolute paths to reference images (space-separated)",
    )
    parser.add_argument(
        "--output-file",
        required=True,
        help="Output path for generated image",
    )
    parser.add_argument(
        "--aspect-ratio",
        required=False,
        default="16:9",
        help="Aspect ratio of the generated image",
    )

    args = parser.parse_args()

    try:
        print(
            generate_image(
                args.prompt_file,
                args.reference_images,
                args.output_file,
                args.aspect_ratio,
            )
        )
    except Exception as e:
        print(f"Error while generating image: {e}")
