import requests
import urllib.parse

class callServiceUrl:
    def __init__(self, resource_id,filters,encoded_filters):
        self.resource_id = resource_id
        self.filters = filters
        self.encoded_filters = encoded_filters
    
    def get_url(self):
        #return f"https://data.gov.il/api/3/action/datastore_search?resource_id={self.resource_id}&filters={self.encoded_filters}"
        return f"https://data.gov.il/api/3/action/datastore_search?resource_id={self.resource_id}&q={self.encoded_filters}"

    def get_data(self):
        url = self.get_url()
        print("get_url",url)
        response = requests.get(url)
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"Error fetching data: {response.status_code} - {response.text}")
        

    def parseData(self,data):
        if data.get("success") and "records" in data["result"]:
            for record in data["result"]["records"]:
                for key, value in record.items():
                  print(f"  {key}: {value}")  
                # print(f"\n📋 שמאי: {record.get('שם שמאי')}")
                # print(f"🏢 כתובת: {record.get('כתובת')}")
                # print(f"☎️ טלפון: {record.get('טלפון')}")
                # print(f"📱 נייד: {record.get('נייד')}")
                # print(f"📧 דוא\"ל: {record.get('דוא~ל')}")
        else:
            print("❌ לא נמצאו תוצאות או תקלה ב־API")

# if __name__ == "__main__":
#     resource_id = "a0839273-c03b-489b-ad51-e5280624ab00"
#     filters = {"שם שמאי": "שלומי שלמה יפה"}
#     encoded_filters = urllib.parse.quote_plus(str(filters).replace("'", '"'))
#     print ("+++++",encoded_filters)
#     service = callServiceUrl(resource_id, filters, encoded_filters)
#     data = service.get_data()
#     service.parseData(data)