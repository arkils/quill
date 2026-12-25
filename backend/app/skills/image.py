import base64

from app.models import client, complete_chat
from app.skills.base import SkillError

ALLOWED_TYPES = {
    "image/png": "image/png",
    "image/jpeg": "image/jpeg",
    "image/jpg": "image/jpeg",
    "image/webp": "image/webp",
    "image/gif": "image/gif",
}
MAX_IMAGE_BYTES = 8 * 1024 * 1024


def read_image(image_base64: str, image_type: str | None, query: str = "") -> str:
    if client() is None:
        raise SkillError("Setup incomplete")
    mime = ALLOWED_TYPES.get((image_type or "image/png").lower())
    if mime is None:
        raise SkillError("Unsupported image type")
    try:
        raw = base64.b64decode(image_base64, validate=True)
    except Exception as error:
        raise SkillError("Could not read the attached image") from error
    if not raw:
        raise SkillError("The attached image is empty")
    if len(raw) > MAX_IMAGE_BYTES:
        raise SkillError("The attached image is too large")

    prompt = (
        "Extract only the facts visible in this image that could help draft an email reply. "
        "Do not invent record status, payment confirmation, assessment outcomes, or policy. "
        "If a needed fact is not visible, say that it is missing. "
        "Return a short plain-text list of facts."
    )
    if query.strip():
        prompt += f"\nThe user query is:\n{query.strip()}"

    return complete_chat(
        [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime};base64,{image_base64}"},
                    },
                ],
            }
        ],
        max_tokens=500,
    )
