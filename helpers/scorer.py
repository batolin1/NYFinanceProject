class Scorer:

    def scoreEvidence (evidence, categoryTable):

        categoryScores = {}
        for key, value in categoryTable.items ():
            categoryScores [key] = 0

        totalScore = 0

        text = (
            evidence.getHeadline () + " " + 
            evidence.getSummary ()).lower ()

        for key, value in categoryTable.items ():
            for keyword in value:
                if keyword.lower() in text:
                    categoryScores [key] += 1
                    totalScore += 1
        categoryScores ['Total Score'] = totalScore
        evidence.setCategoryScores (categoryScores)

        return evidence
