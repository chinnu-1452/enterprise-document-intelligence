from typing import Dict, Any, Tuple, List
from pydantic import ValidationError

from backend.app.schemas.invoice import InvoiceExtraction
from backend.app.schemas.contract import ContractExtraction
from backend.app.schemas.form import FormExtraction
from backend.app.utils.logging import logger


class SchemaValidator:
    """Validates raw extracted model outputs against strict Pydantic document schemas."""

    @classmethod
    def validate_and_clean(
        cls, document_type: str, data: Dict[str, Any]
    ) -> Tuple[bool, Dict[str, Any], List[str]]:
        """
        Validate and normalize extracted data dictionary.
        Returns (is_valid, validated_data_dict, error_messages).
        """
        errors: List[str] = []
        try:
            if document_type == "invoice":
                model_instance = InvoiceExtraction.model_validate(data)
                cleaned = model_instance.model_dump()
            elif document_type == "contract":
                model_instance = ContractExtraction.model_validate(data)
                cleaned = model_instance.model_dump()
            elif document_type == "form":
                model_instance = FormExtraction.model_validate(data)
                cleaned = model_instance.model_dump()
            else:
                return True, data, []

            return True, cleaned, []

        except ValidationError as ve:
            for err in ve.errors():
                loc = " -> ".join([str(x) for x in err.get("loc", [])])
                msg = err.get("msg", "Validation error")
                errors.append(f"{loc}: {msg}")
            logger.warning(f"Schema validation failed for {document_type}: {errors}")
            return False, data, errors
        except Exception as ex:
            errors.append(f"Unexpected validation exception: {str(ex)}")
            return False, data, errors
