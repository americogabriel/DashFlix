import pandas as pd
import requests

df = pd.read_csv('filmes_filtrados.csv') # O arquivo CSV com os filmes
api_key = '6b3c0898' # chave de acesso a API


for titulo in df['original_title']: # Caminha por todas as linhas da coluna titulos do arquivo CSV
    titulo_csv = titulo

    # A url da API que tem os mesmo filmes em formato json e vai ser usada para pesquisar o filme do csv na API e verificar com as informações da API se ele tem ou não oscar
    url = f"https://www.omdbapi.com/?s={titulo_csv}apikey={api_key}"
    response = requests.get(url)
    data = response.json()

    if data.get("Response") == True:
        id_filme = data['imdbID'] # Salva o id do filme para entrarmos no detalhe do filme e ter acesso a informação de oscar
        url_detalhes = f"https://www.omdbapi.com/?i={id_filme}apikey={api_key}"
        response2 = requests.get(url_detalhes).json() # faz a requisição na API e caso der tudo certo, restorna Response = True e nossa busca em formato Json
        
        if response2.get("Response") == True: # Se a requisição retornar True e o resultado
            if "Won" in response2.get("Awards") and "Oscar" or "Oscars" in response2.get("Awards"): # checa se no campo 'Awards' tem as palavras 'Won' e 'Oscar' e deixa ganhou oscar como 1
                tem_oscar = 1
            else: # se não encontrar nenhuma das palavras no campo Awards, o filme não possui um oscar
                tem_oscar = 0
        else:
            print("Não foi possível acessar os detalhes do filme na API")
    else:
        print("Falha ao pesquisar filme na API")
        
     
    

