def serialize_doc(doc: dict) -> dict:
    print("In srialize")
    doc["id"] = str(doc["_id"])
    del doc["_id"]
    print("from serialize", doc)
    
    return doc
def serialize_list(docs):
    return [serialize_doc(doc) for doc in docs]
def deserialize_doc(doc: dict) -> dict:
    doc["_id"] = doc.pop("id")
    return doc

