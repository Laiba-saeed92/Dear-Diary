from typing import List, Optional

def serialize_doc(doc: dict, exclude_fields: Optional[List[str]] = None) -> dict:
    # Make a shallow copy to avoid mutating the original
    doc_copy = doc.copy()

    # Optional exclusion
    if exclude_fields:
        for field in exclude_fields:
            doc_copy.pop(field, None)

    # Convert _id to id
    if "_id" in doc_copy:
        doc_copy["id"] = str(doc_copy["_id"])
        del doc_copy["_id"]

    return doc_copy


def serialize_list(docs: List[dict], exclude_fields: Optional[List[str]] = None) -> List[dict]:
    return [serialize_doc(doc, exclude_fields) for doc in docs]


def deserialize_doc(doc: dict) -> dict:
    doc_copy = doc.copy()
    if "id" in doc_copy:
        doc_copy["_id"] = doc_copy.pop("id")
    return doc_copy



