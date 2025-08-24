def weekly_differential(weeks):
    """Calculates the % difference for each week to the previous week, starting with the second week"""
    diffs = []
    for i in range(1, len(weeks)):
        if weeks[i - 1] == 0:
            diffs.append(1)
        else:
            diffs.append(weeks[i] / weeks[i - 1])
    return diffs


def ten_percent_rule(last_weeks):
    if len(last_weeks) == 0:
        return 20, False

    last_weeks = last_weeks[-3:]
    diffs = weekly_differential(last_weeks)
    if all(diff > 1 for diff in diffs):
        print("Reducing")
        return round(sum(last_weeks) / len(last_weeks) * 0.97), True

    if last_weeks[-1] == 0:
        return round(sum(last_weeks) / (len(last_weeks) - 1)), False

    return round(last_weeks[-1] * 1.1), False


# Test the function
if __name__ == "__main__":
    print(f"Week 1: {ten_percent_rule([20, 22, 24])}")
    print(f"Week 2: {ten_percent_rule([20, 22, 24, 0, 23])}")
    print(f"Week 3: {ten_percent_rule([20, 22, 24, 0, 23, 25])}")
    print(f"Week 4: {ten_percent_rule([20, 22, 24, 0, 23, 25, 28])}")
    print(f"Week 4: {ten_percent_rule([])}")
