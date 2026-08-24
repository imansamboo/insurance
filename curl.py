#curl
# curl 'https://eservices.tamin.ir/api/announcement/share/0073076724/3322075325747/pdf' \
#   -H 'accept: application/json, text/plain, */*' \
#   -H 'accept-language: en-US,en;q=0.9,fa;q=0.8' \
#   -H 'priority: u=1, i' \
#   -H 'referer: https://eservices.tamin.ir/view/' \
#   -H 'sec-ch-ua: "Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"' \
#   -H 'sec-ch-ua-mobile: ?0' \
#   -H 'sec-ch-ua-platform: "Windows"' \
#   -H 'sec-fetch-dest: empty' \
#   -H 'sec-fetch-mode: cors' \
#   -H 'sec-fetch-site: same-origin' \
#   -H 'user-agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36' \
#   -H 'cookie: __arcsjs=2976fe2f5ab274ff149c0d475acd72cd; __arcsjsc=arcookie-1763821985-0cad8df0920a7474e3e76879b2bd8920; TS01ff69d8=0121c0fa4704723373785139e5107ccf63c657fa1256d7e14cda9fa4a9ad54c1e9e026e8e1cc4042fa71827b181754a4a4fdc823fa; TS01d071a3=01b72cee7e4eb0dcd754f6d027b1fe5957081eeb1b5e77b0197f72a661cd8925d0fe4e76603a6ce21af2af79998b680df3cfb1899d; ADRUM_BTa=R:32|g:b27129da-7b03-4faf-b1cd-d029ed5d28d6|n:customer1_1fce2bb3-1d54-48de-942d-90e3357770b0; ADRUM_BT1=R:32|d:40; SameSite=None; MY_SESSION=!BeSTKVITQZ7i7CuPjwFc6Z1bFJu9claXEwwlSaIWCyJ1u8tvrMATIkJO9V6uPB4aQHJgy+oDhwF5hg==' \
#   --compressed


#sample code


import requests
import base64

url = "https://eservices.tamin.ir/api/announcement/share/0073076724/3322075325747/pdf"

headers = {
    "accept": "application/json, text/plain, */*",
    "accept-language": "en-US,en;q=0.9,fa;q=0.8",
    "priority": "u=1, i",
    "referer": "https://eservices.tamin.ir/view/",
    "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
}

cookies = {
    "__arcsjs": "2976fe2f5ab274ff149c0d475acd72cd",
    "__arcsjsc": "arcookie-1763821985-0cad8df0920a7474e3e76879b2bd8920",
    "TS01ff69d8": "0121c0fa4704723373785139e5107ccf63c657fa1256d7e14cda9fa4a9ad54c1e9e026e8e1cc4042fa71827b181754a4a4fdc823fa",
    "TS01d071a3": "01b72cee7e4eb0dcd754f6d027b1fe5957081eeb1b5e77b0197f72a661cd8925d0fe4e76603a6ce21af2af79998b680df3cfb1899d",
    "ADRUM_BTa": "R:32|g:b27129da-7b03-4faf-b1cd-d029ed5d28d6|n:customer1_1fce2bb3-1d54-48de-942d-90e3357770b0",
    "ADRUM_BT1": "R:32|d:40",
    "SameSite": "None",
    "MY_SESSION": "!BeSTKVITQZ7i7CuPjwFc6Z1bFJu9claXEwwlSaIWCyJ1u8tvrMATIkJO9V6uPB4aQHJgy+oDhwF5hg==",
}

resp = requests.get(url, headers=headers, cookies=cookies)
data = resp.json()

if int( data.get("total", 0)) == 0:
    print("could not find any record")
    exit()
pdf_b64 = data.get("list")[0].get("pdf")
pdf_bytes = base64.b64decode(pdf_b64)
with open("sampleee.pdf", "wb") as f:
    f.write(pdf_bytes)