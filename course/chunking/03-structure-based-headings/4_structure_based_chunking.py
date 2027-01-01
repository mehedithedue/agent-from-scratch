import re
import json

def structure_based_chunking(text):
    chunks = []
    current_heading = None
    current_number = None
    current_parent = None
    current_content = []
    # Store heading hierarchy
    heading_map = {}
    # Store content before the first numbered heading
    preamble = []
    lines = text.splitlines()
    # Correctly detects:
    # 1. System Overview
    # 2. System Architecture
    # 2.1 API Gateway
    # 2.2 User Service
    heading_pattern = r"^(\d+(?:\.\d+)*)(?:\.)?\s+(.+)$"

    def save_chunk():
        if current_heading and current_content:
            chunks.append({
                "heading": current_heading,
                "section_number": current_number,
                "parent_heading": current_parent,
                "content": "\n".join(current_content)
            })

    for line in lines:
        line = line.strip()
        if not line:
            continue
        heading_match = re.match(heading_pattern, line)

        if heading_match:
            # Save previous section
            save_chunk()
            section_number = heading_match.group(1)
            heading_title = heading_match.group(2)
            current_number = section_number
            current_heading = line
            current_content = []

            # Determine parent heading
            if "." in section_number:
                parent_number = section_number.rsplit(".", 1)[0]
                current_parent = heading_map.get(parent_number)
            else:
                current_parent = None
            # Store this heading for future child sections
            heading_map[section_number] = line

        else:
            # Content before the first numbered heading
            if current_heading is None:
                preamble.append(line)

            else:
                current_content.append(line)

    # Save the final section
    save_chunk()

    # Preserve document title and metadata
    if preamble:
        chunks.insert(0, {
            "heading": "Document Information",
            "section_number": None,
            "parent_heading": None,
            "content": "\n".join(preamble)
        })
    return chunks

# Read document
with open(
    "software_architecture.txt",
    "r",
    encoding="utf-8"
) as file:
    document = file.read()

# Generate chunks
chunks = structure_based_chunking(document)

# Display chunks
for index, chunk in enumerate(chunks, start=1):
    print(f"\n--- Chunk {index} ---")
    print("Heading:", chunk["heading"])
    print("Section Number:", chunk["section_number"])
    print("Parent:", chunk["parent_heading"])
    print("Content:", chunk["content"])

# Save chunks as JSON
with open(
    "chunks.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(
        chunks,
        file,
        indent=4,
        ensure_ascii=False
    )
print("\nTotal Chunks:", len(chunks))