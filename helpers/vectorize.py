from structures import Event
import string
from collections import Counter 

class Vectorize:

    def createVectorizedArray(event, wordsDictionary, synonyms):

        counts = wordsDictionary.copy()
        totalWords = 0
        translator = str.maketrans("", "", string.punctuation)

        for evidence in event.getEvidences():
            text = f"{evidence.getHeadline()} {evidence.getSummary()}"

            words = text.lower().translate(translator).split()
            totalWords += len (words)

            for word in words:
                category = synonyms.get(word)
                if category is not None:
                    counts[category] += 1.0

        # Additionally, want to normalize by the number of articles showing up. Avoids overcounting
        # due to pure sheer number of articles. 
        for key, value in counts.items ():
            counts[key] = value / totalWords

        # Perhaps length itself is a variable of importance. We don't want to lose this info. 
        counts['Text Length'] = totalWords

        return counts
            

            