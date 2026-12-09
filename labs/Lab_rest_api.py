import requests

# เรียก API แบบพื้นฐาน
response = requests.get("https://jsonplaceholder.typicode.com/users")

# ตรวจสอบผลลัพธ์
#print(response.status_code) #200
#print (response.headers) # Header va response

data=response.json () # แปลง JSON - > Python list / dict
#print(type(data)) #<class 'list '>
print(data[0]) # dict ของ user คนแรก


url = "https://jsonplaceholder.typicode.com/posts?userld=1"
response_2 = requests.get(url)

params = {"userld": 1,"limit": 5}
response_2 = requests.get (
    "https://jsonplaceholder.typicode.com/posts",
    params =params)