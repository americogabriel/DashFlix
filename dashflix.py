import os
import queue
import re
import threading
import time
from urllib.parse import quote_plus

import pandas as pd
import requests


def parse_oscar_wins(awards):
    if not isinstance(awards, str):
        return 0
    m = re.search(r'Won (\d+) Oscar', awards)
    if m:
        return int(m.group(1))
    m = re.search(r'Won (\d+) Oscars', awards)
    if m:
        return int(m.group(1))
    m = re.search(r'(\d+) Oscar', awards)
    if m:
        return int(m.group(1))
    return 0


def get_movie_data(title, api_key, session):
    base_url = 'https://www.omdbapi.com/'
    title_enc = quote_plus(title)

    # Busca pelo título exato primeiro
    url = f"{base_url}?t={title_enc}&apikey={api_key}"
    response = session.get(url, timeout=10)
    data = response.json()
    if data.get('Response') == 'True':
        return data

    # Se não encontrar título exato, faz busca por palavra-chave e usa o primeiro resultado
    url_search = f"{base_url}?s={title_enc}&apikey={api_key}"

    response_search = session.get(url_search, timeout=10)

    search_data = response_search.json()

    if search_data.get('Response') == 'True' and 'Search' in search_data and len(search_data['Search']) > 0:

        imdb_id = search_data['Search'][0].get('imdbID')
        if imdb_id:
            url_detail = f"{base_url}?i={imdb_id}&apikey={api_key}"

            response_detail = session.get(url_detail, timeout=10)

            detail_data = response_detail.json()
            
            if detail_data.get('Response') == 'True':
                return detail_data

    return None


def worker(title_stack, results, finished_count, total_count, api_key, lock):
    session = requests.Session()
    while True:
        try:
            index, title = title_stack.get_nowait()
        except queue.Empty:
            return

        movie_data = get_movie_data(title, api_key, session)
        if movie_data is None:
            result = ('N/A', 0)
        else:
            result = (
                movie_data.get('Director', 'N/A'),
                parse_oscar_wins(movie_data.get('Awards', '')),
            )

        with lock:
            results[index] = result
            finished_count[0] += 1
            print(f'[{finished_count[0]}/{total_count}] consultando: {title}')

        title_stack.task_done()
        time.sleep(0.25)


def main():
    input_path = 'filmes_filtrados.csv'
    output_path = 'filmes_filtrados_com_diretor_oscar.csv'
    api_key = '6b3c0898'
    chunk_size = 50
    max_workers = 6

    if os.path.exists(output_path):
        os.remove(output_path)

    total_lines = sum(1 for _ in open(input_path, encoding='utf-8')) - 1
    processed = 0
    first_chunk = True

    for chunk in pd.read_csv(input_path, chunksize=chunk_size):
        title_stack = queue.LifoQueue()
        results = {}
        lock = threading.Lock()
        finished_count = [processed]

        for index, title in enumerate(chunk['original_title']):
            title_stack.put((index, title))

        threads = []
        for _ in range(max_workers):
            t = threading.Thread(
                target=worker,
                args=(title_stack, results, finished_count, total_lines, api_key, lock),
                daemon=True,
            )
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        processed = finished_count[0]
        chunk['director'] = [results[i][0] for i in range(len(chunk))]
        chunk['oscar_wins'] = [results[i][1] for i in range(len(chunk))]
        chunk.to_csv(output_path, index=False, mode='a', header=first_chunk)
        first_chunk = False

    print('Arquivo salvo:', output_path)


if __name__ == '__main__':
    main()
        