from structures import Sector, TimeseriesElement, Ticker
import numpy

class TimeseriesCreator:
        
    def createTimeseriesForSector(sector):

        tickers = sector.getTickers()
        numberOfTickers = len(tickers)

        timeseriesLengths = [len(ticker.getTimeseries()) for ticker in tickers]
        timeseriesLength = max(timeseriesLengths)

        referenceTicker = None
        for ticker, tl in zip(tickers, timeseriesLengths):
            if tl == timeseriesLength:
                referenceTicker = ticker
                break

        timeseriesDates = [
            te.getDate()
            for te in referenceTicker.getTimeseries()
        ]

        timeseriesMaps = []
        for ticker in tickers:
            timeseriesMap = {}
            for timeseriesElement in ticker.getTimeseries():
                timeseriesMap[timeseriesElement.getDate()] = timeseriesElement
            timeseriesMaps.append(timeseriesMap)

        variations = []
        sectorTimeseries = []

        for i in range(timeseriesLength):

            date = timeseriesDates[i]

            variation = 0.0
            weightingTerm = 0.0

            for timeseriesMap in timeseriesMaps:

                timeseriesElement = timeseriesMap.get(date)

                if timeseriesElement is not None:
                    variation += timeseriesElement.getVariation()
                    weightingTerm += 1.0

            if weightingTerm == 0:
                variations.append(0.0)
            else:
                variations.append(variation / weightingTerm)

        reversedVariations = variations[::-1]
        reversedPrices = numpy.exp(numpy.cumsum(reversedVariations))
        prices = reversedPrices[::-1]

        logPrices = numpy.log(prices)

        for i in range(timeseriesLength):

            timeseriesElement = TimeseriesElement()
            timeseriesElement.setDate(str(timeseriesDates[i]))
            timeseriesElement.setVariation(variations[i])
            timeseriesElement.setPrice(prices[i])
            timeseriesElement.setLogPrice(logPrices[i])

            sectorTimeseries.append(timeseriesElement)

        return sectorTimeseries