"""Descriptive matched correctness on a fixed set of labeled events."""
from collections import Counter, defaultdict
from math import fsum


def paired_event_accuracy(rows):
    """Compare two predictions for each identical event and stratum.

    Rows are (event_id, stratum, actual, first_prediction, second_prediction).
    IDs and class values are not returned. This is a descriptive paired
    comparison, not a significance test, confidence interval or independence claim.
    """
    seen=set()
    by_stratum=defaultdict(Counter)
    total=Counter()
    states=("both_correct","first_only_correct","second_only_correct","both_incorrect")
    for event,stratum,actual,first,second in rows:
        if (not isinstance(event,str) or not event or event in seen
                or not isinstance(stratum,str) or not stratum
                or any(not isinstance(x,str) or not x for x in (actual,first,second))):
            raise ValueError("Each paired event requires a unique ID, stratum and three explicit labels")
        seen.add(event)
        state=states[(0 if actual==first else 2)+(0 if actual==second else 1)]
        by_stratum[stratum][state]+=1
        total[state]+=1
    if not seen:
        raise ValueError("No paired test events")

    def summarize(count):
        n=sum(count.values())
        a=count["both_correct"]+count["first_only_correct"]
        b=count["both_correct"]+count["second_only_correct"]
        return {"events":n,"first_correct":a,"second_correct":b,
                **{k:count[k] for k in states},
                "first_accuracy":a/n,"second_accuracy":b/n,"accuracy_difference":(b-a)/n}
    groups=[summarize(by_stratum[key]) for key in sorted(by_stratum)]
    result=summarize(total)
    result["strata"]=len(groups)
    result["first_macro_stratum_accuracy"]=fsum(g["first_accuracy"] for g in groups)/len(groups)
    result["second_macro_stratum_accuracy"]=fsum(g["second_accuracy"] for g in groups)/len(groups)
    result["macro_stratum_accuracy_difference"]=fsum(g["accuracy_difference"] for g in groups)/len(groups)
    result["stratum_results"]=[{"ordinal":i+1,**g} for i,g in enumerate(groups)]
    return result
