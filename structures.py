import uuid
from datetime import datetime

class TimeseriesElement:

    def __init__ (self):
        self.id = str (uuid.uuid4 ())
        self.date = None
        self.price = None
        self.logPrice = None
        self.variation = None

    def setId (self, id):
        self.id = id 

    def setDate (self, date):
        self.date = datetime.fromisoformat (date)

    def setPrice (self, price):
        self.price = price

    def setLogPrice (self, logPrice):
        self.logPrice = logPrice

    def setVariation (self, variation):
        self.variation = variation

    def getDate (self):
        return self.date

    def getPrice (self):
        return self.price

    def getLogPrice (self):
        return self.logPrice

    def getVariation (self):
        return self.variation

    def getId (self):
        return self.id

class Ticker:

    def __init__ (self):
        self.id = str (uuid.uuid4 ())
        self.name = None
        self.timeseries = []

    def setId (self, id):
        self.id = id
    
    def setName (self, name):
        self.name = name 

    def setTimeseries (self, timeseries):
        self.timeseries = timeseries

    def getId (self):
        return self.id
    
    def getName (self):
        return self.name 

    def getTimeseries (self):
        return self.timeseries

class Sector:

    def __init__ (self):
        self.id = str (uuid.uuid4 ())
        self.name = None
        self.timeseries = []
        self.tickers = []

    def setId (self, id):
        self.id = id

    def setTimeseries (self, timeseries):
        self.timeseries = timeseries

    def setName (self, name):
        self.name = name

    def setTickers (self, tickers):
        self.tickers = tickers

    def getName (self):
        return self.name 

    def getTickers (self):
        return self.tickers

    def getTimeseries (self):
        return self.timeseries

    def getId (self):
        return self.id

class Evidence:

    def __init__ (self):
        self.id = str (uuid.uuid4 ())
        self.headline = None
        self.summary = None
        self.date = None
        self.categoryScores = {}

    def setId (self, id):
        self.id = id

    
    def setHeadline (self, headline):
        self.headline = headline

    def setSummary (self, summary):
        self.summary = summary

    def setDate (self, date):
        self.date = datetime.fromisoformat (date)

    def setCategoryScores (self, categoryScores):
        self.categoryScores = categoryScores

    def getId (self):
        return self.id
    
    def getHeadline (self):
        return self.headline

    def getSummary (self):
        return self.summary

    def getDate (self):
        return self.date

    def getCategoryScores (self):
        return self.categoryScores


class Trigger:

    def __init__ (self):
        self.id = str (uuid.uuid4 ())
        self.timeseriesElement = None
        self.sector = None
        self.percentile = None
        self.date = None

    def setId (self, id):
        self.id = id

    def setDate (self, date):
        self.date = datetime.fromisoformat (date)

    def setTimeseriesElement (self, timeseriesElement):
        self.timeseriesElement = timeseriesElement

    def setSector (self, sector):
        self.sector = sector

    def setPercentile (self, percentile):
        self.percentile = percentile

    def getId (self):
        return self.id

    def getTimeseriesElement (self):
        return self.timeseriesElement

    def getSector (self):
        return self.sector

    def getPercentile (self):
        return self.percentile

    def getDate (self):
        return self.date

class Event:

    def __init__ (self):
        self.id = str (uuid.uuid4 ())
        self.evidences = []
        self.date = None
        self.categoryScores = {}
        self.topEvidenceByCategory = {}
    
    def setTopEvidenceByCategory (self, topEvidenceByCategory):
        self.topEvidenceByCategory = topEvidenceByCategory

    def setId (self, id):
        self.id = id

    def setDate (self, date):
        self.date = datetime.fromisoformat (date)

    def setEvidences (self, evidences):
        self.evidences = evidences

    def setCategoryScores (self, categoryScores):
        self.categoryScores = categoryScores

    def getId (self):
        return self.id

    def getEvidences (self):
        return self.evidences

    def getCategoryScores (self):
        return self.categoryScores

    def getTopEvidenceByCategory (self):
        return self.topEvidenceByCategory
    
    def getDate (self):
        return self.date