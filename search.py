from concurrent.futures import ThreadPoolExecutor, as_completed
from concurrent.futures import ProcessPoolExecutor

from file_utils import split_into_chunks

def sequential_search(lines, target):
    found = []
    for i, line in enumerate(lines):
        if target in line:
            found.append((i + 1, line.rstrip("\n")))
    return found


def _search_chunk_proxy(args):
    start_line, chunk_lines, target = args
    res = []
    for idx, line in enumerate(chunk_lines):
        if target in line:
            res.append((start_line + idx, line.rstrip("\n")))
    return res


def parallel_search(lines, target, chunk_size=500, max_workers=4, use_processes=False, progress_callback=None):
    found = []
    chunks = split_into_chunks(lines, chunk_size)
    total_chunks = len(chunks)

    if use_processes:

        with ProcessPoolExecutor(max_workers=max_workers) as exe:
            futures = [exe.submit(_search_chunk_proxy, (start, c, target)) for (start, c) in chunks]
            completed = 0
            for fut in as_completed(futures):
                res = fut.result()
                if res:
                    found.extend(res)
                completed += 1
                if progress_callback:
                    progress_callback(completed / total_chunks)
    else:
        with ThreadPoolExecutor(max_workers=max_workers) as exe:
            futures = [exe.submit(_search_in_memory, start, c, target) for (start, c) in chunks]
            completed = 0
            for fut in as_completed(futures):
                res = fut.result()
                if res:
                    found.extend(res)
                completed += 1
                if progress_callback:
                    progress_callback(completed / total_chunks)


    found.sort(key=lambda x: x[0])
    return found


def _search_in_memory(start_line, chunk_lines, target):
    res = []
    for idx, line in enumerate(chunk_lines):
        if target in line:
            res.append((start_line + idx, line.rstrip("\n")))
    return res
