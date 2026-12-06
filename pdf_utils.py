"""PDF helper utilities used by layout_detector_service."""

import io
import logging

logger = logging.getLogger(__name__)


def is_pdf_encrypted(file_bytes: bytes) -> bool:
    """
    Return True if the PDF is password-protected and cannot be opened without one.

    Tries PyMuPDF first, then pypdf. If neither library is installed, falls back
    to looking for an /Encrypt entry in the raw bytes.
    """
    if not file_bytes:
        return False

    try:
        import fitz  # PyMuPDF
        with fitz.open(stream=file_bytes, filetype="pdf") as doc:
            # needs_pass is True only when a user password is required to open it
            return bool(doc.needs_pass)
    except ImportError:
        pass
    except Exception as e:
        logger.debug(f"PyMuPDF could not inspect PDF for encryption: {e}")

    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(file_bytes))
        if not reader.is_encrypted:
            return False
        # Encrypted with an empty user password (owner-password only) is still readable
        try:
            return reader.decrypt("") == 0
        except Exception:
            return True
    except ImportError:
        pass
    except Exception as e:
        logger.debug(f"pypdf could not inspect PDF for encryption: {e}")

    return b"/Encrypt" in file_bytes[-4096:] or b"/Encrypt" in file_bytes[:4096]
