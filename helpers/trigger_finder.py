from structures import Trigger, Ticker
import numpy 

# A class to find the triggers, given a particular sector. 
class TriggerFinder:

    def __init__ (self, sector, percentile):

        self.sector = sector
        self.percentile = percentile

        # The triggers.
        self.triggers = []

    def execute (self):

        # Finds the timeseries elements where variation above the threshold. 
        timeseries = self.sector.getTimeseries ()
        
        variations  = [
            numpy.abs (timeseriesElement.getVariation ()) for timeseriesElement in timeseries]
        threshold = numpy.percentile (variations, self.percentile)
        relevantTimeseriesElements = []

        for timeseriesElement in timeseries:
            if numpy.abs (timeseriesElement.getVariation ()) > threshold:
                relevantTimeseriesElements.append (timeseriesElement)

        # Creates the triggers.
        for timeseriesElement in relevantTimeseriesElements:

            trigger = Trigger ()
            trigger.setPercentile (self.percentile)
            trigger.setSector (self.sector)
            trigger.setTimeseriesElement (timeseriesElement)
            date = str(timeseriesElement.getDate ())
            trigger.setDate (date)

            self.triggers.append (trigger)

    def getTriggers (self):
        return self.triggers
