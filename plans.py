import heapq



class UsageProfile:
    def __init__(self, raw_df, by_day_hour, by_month_year, cost_for_kwh, days_covered):
        self.raw_df = raw_df
        self.by_day_hour = by_day_hour
        self.by_month_year = by_month_year
        self.cost_for_kwh = cost_for_kwh
        self.days_covered = days_covered



class Plan:
    def __init__(self, provider, name, discount, days, hours, plan_type,
                 params , membership_req , notes):
        self.provider = provider
        self.name = name
        self.discount = float(discount)
        self.days = days
        self.hours = hours
        self.plan_type = plan_type
        self.params = params
        self.membership_req = membership_req
        self.notes = notes

    def __repr__(self) -> str:
        return "Plan(" + str(self.provider) + " , " + str(self.name) + ")"



class MaxHeap:
    def __init__(self):
        self._heap = []
        self._counter = 0  # שובר שוויון למקרה של חיסכון זהה בין שני מסלולים

    def push(self, savings , plan):
        heapq.heappush(self._heap, (-savings, self._counter, plan))
        self._counter += 1

    def pop(self):
        if not self._heap:
            raise IndexError("ה-MaxHeap ריק")
        neg_savings, _, plan = heapq.heappop(self._heap)
        return -neg_savings, plan

    def pop_top(self, k):
        plan_list = []
        for _ in range(min(k , len(self._heap))):
            plan_list.append(self.pop())
        return plan_list

    def __len__(self):
        return len(self._heap)



    