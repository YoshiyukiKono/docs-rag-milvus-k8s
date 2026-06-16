from main import IngestRequest, ingest

if __name__ == "__main__":
    print(ingest(IngestRequest(reset=True)))
