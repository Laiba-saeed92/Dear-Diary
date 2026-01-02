def serialize_doc(doc: dict) -> dict:
    doc["id"] = str(doc["_id"])
    del doc["_id"]
    return doc
def serialize_list(docs):
    return [serialize_doc(doc) for doc in docs]
def deserialize_doc(doc: dict) -> dict:
    doc["_id"] = doc.pop("id")
    return doc

