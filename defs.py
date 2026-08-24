from fastapi import status

fetch_pdf_response_map = {
    411: {"http_code": status.HTTP_500_INTERNAL_SERVER_ERROR, "error_code": "411" ,"error_message": "bad config for gateway"},
    404: {"http_code": status.HTTP_200_OK, "error_code": "404", "error_message": "not found"},
    500: {"http_code": status.HTTP_500_INTERNAL_SERVER_ERROR, "error_code": "500", "error_message": "some thing bad happened in fetching pdf from gateway"}, 
    200: {"http_code": status.HTTP_200_OK, "error_code": "", "error_message": ""}, 
}