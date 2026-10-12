from cvc5 import Kind

from Tools.ExpandedCVC5 import ExpandedCVC5


class LogicNode:
    def __init__(self, parent, cond, exp_slv: ExpandedCVC5):
        self.parent = parent
        self.__exp_slv = exp_slv
        self.trueChild = None
        self.falseChild = None
        self.__exp = cond
        self.varCacheDict = dict()
        self.__detailCond = None

    def isRoot(self):
        return self.parent is None

    def setTrueChild(self, node):
        self.trueChild = node

    def setFalseChild(self, node):
        self.falseChild = node

    def getTrueChildDict(self):
        return self.trueChild.varCacheDict

    def getFalseChildDict(self):
        return self.falseChild.varCacheDict

    def getChildUpdatedVars(self):
        outcome = set()
        if self.trueChild is not None:
            outcome = outcome.union(self.trueChild.varCacheDict.keys())
        if self.falseChild is not None:
            outcome = outcome.union(self.falseChild.varCacheDict.keys())
        return outcome

    def isLeaf(self):
        return self.trueChild is None and self.falseChild is None

    def updateVar(self, varCallName, exp):
        self.varCacheDict[varCallName] = exp

    def getValue(self, varCallName):
        value = self.varCacheDict.get(varCallName, None)
        if value is not None:
            return value
        elif self.parent is None:
            return None
        else:
            return self.parent.getValue(varCallName)

    def getTotalCond(self):
        if self.__detailCond is not None:
            return self.__detailCond
        else:
            conds = list()
            current = self
            while current.parent is not None:
                conds.append(current.__exp)
                current = current.parent
            if len(conds) == 1:
                return conds[0]
            else:
                return self.__exp_slv.mkTerm(Kind.AND, *conds)

    def getAllUpdatedVar(self):
        outcome = set()
        outcome = outcome.union(self.varCacheDict.keys())
        if self.trueChild is not None:
            outcome = outcome.union(self.trueChild.getAllUpdatedVar())
        if self.falseChild is not None:
            outcome = outcome.union(self.falseChild.getAllUpdatedVar())
        return outcome
