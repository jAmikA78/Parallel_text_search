def read_file_lines(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.readlines()


def split_into_chunks(lines, chunk_size):
    chunks = []
    total = len(lines)
    for i in range(0, total, chunk_size):
        start = i + 1
        chunk = lines[i:i+chunk_size]
        chunks.append((start, chunk))
    return chunks
