import yfinance
import numpy
from structures import TimeseriesElement
from constants import Constants

class YFinanceLoader:

    def __init__ (self, tickers, tickerIds):
        self.tickers = tickers
        self.tickerIds = tickerIds
        self.outputElements = []
        self.data = None

    def importData (self):

        data = yfinance.download (
            self.tickers,
            period=Constants.YFINANCE_PERIOD,
            interval=Constants.YFINANCE_INTERVAL
        )
        # data = data.ffill ().dropna ()

        self.data = data

    def createTimeseriesForSingleTicker (self, ticker, tickerId):

        stockValue = self.data [Constants.YFINANCE_TRACKER][ticker]
        previousClose = stockValue.shift (1)
        price = stockValue
        logPrice = numpy.log (stockValue)
        variation = numpy.log (stockValue / previousClose)

        timeseries = []

        for date in stockValue.index:

            # Skip first row: no previous close, so variation is NaN.
            if numpy.isnan (variation.loc [date]):
                continue

            timeseriesElement = TimeseriesElement ()
            timeseriesElement.setDate (str (date) [0:10])
            timeseriesElement.setPrice (price.loc [date])
            timeseriesElement.setLogPrice (logPrice.loc [date])
            timeseriesElement.setVariation (variation.loc [date])
            timeseries.append (timeseriesElement)

        return timeseries

    def createTimeseries (self):

        for tickerId, ticker in zip (self.tickerIds, self.tickers):
            timeseries = self.createTimeseriesForSingleTicker (ticker, tickerId)
            self.outputElements.append (timeseries)

    def getTickerIds (self):
        return self.tickerIds

    def getOutputElements (self):
        return self.outputElements

