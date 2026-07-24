from structures import Event
from constants import Constants

class EventCreator:

    def createEvent (date, evidences, topEvidenceByCategory):

        eventCategoryScores = {}

        for key, value in evidences [0].getCategoryScores ().items ():
            eventCategoryScores [key] = 0
        
        for evidence in evidences: 
            for key, value in evidence.getCategoryScores ().items ():
                eventCategoryScores [key] += value
        
        event = Event ()
        event.setDate (date)
        # event.setCategoryScores (eventCategoryScores)
        event.setEvidences (evidences)
        event.setTopEvidenceByCategory (topEvidenceByCategory)

        # Normalize the scores by category by the total number of publications of the day. 
        totalEvidences = len (evidences)
        for key, value in eventCategoryScores.items ():
            eventCategoryScores[key] = value / totalEvidences
        event.setCategoryScores (eventCategoryScores)



        return event

        