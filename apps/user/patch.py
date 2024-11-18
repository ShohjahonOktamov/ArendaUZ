import requests

url = "http://localhost:8000/api/users/auth/complete/"

access = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoiYWNjZXNzIiwiZXhwIjoxNzMxOTE4Njk1LCJpYXQiOjE3MzE5MTUwOTUsImp0aSI6Ijc4MWM0ZGJhNGFiNDRhNDRhODZjZWE3YmQ1ZTViZDE5IiwidXNlcl9pZCI6Mn0.YFgs2sblZapjyqgUU_FAnVCHUZyhs4GY7iT_jTSCkRQ"

headers = {"Authorization": f"Bearer {access}"}

data = {"first_name": "John", "last_name": "Doe"}

print(requests.patch(url=url, headers=headers, data=data).json())
