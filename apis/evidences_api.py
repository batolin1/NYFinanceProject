import requests
import pandas as pd
import numpy
import time 

from structures import Evidence
from constants import Constants


class EvidencesApi: 

    def __init__(self, year, month):

        self.url = Constants.API_LINK.format (year=year, month=month)

        self.params = {
            "api-key": Constants.API_KEY,
        }

        self.year = year
        self.month = month
        self.articles = []


    def fetchArticles (self):
        # Wait default time before fetching. This avoids overloading. 
        time.sleep (Constants.API_SLEEP)
        r = requests.get (self.url, params=self.params)
        data = r.json ()
        self.articles = data["response"]["docs"]


    def parseArticlesToEvidences (self):

        evidences = []
        for article in self.articles:
            if article == None:
                print ("None Article")
                continue
            headlineBody = article.get ("headline")
            date = article.get ("pub_date")
            summary = article.get("abstract")
            if headlineBody == None or date == None or summary == None:
                print ("None article at")
                print ("headlineBody = " , headlineBody)
                print ("summary = ", summary)
                print ("date = ", date)
                continue
            headline = headlineBody.get ("main")
            if headline == None:
                print ("None headline :", headline)
                continue
            evidence = Evidence ()
            evidence.setHeadline (headline)
            evidence.setDate (date [0:10])
            evidence.setSummary (summary)
            evidences.append (evidence)

        return evidences