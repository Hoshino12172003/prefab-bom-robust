"""Finite-scenario extensive form. No solver dispatch or answer-dependent bounds."""
from collections import Counter, defaultdict
from math import lcm

import gurobipy as gp
from gurobipy import GRB

from .adapter import require
from .direct_input import Input, RECEIPT
from .verification import zero_order


class Direct:
    def __init__(self, data: Input, env):
        self.identity = data.identity()
        self.data = data
        i = data.inst
        self.model = gp.Model("V301", env=env)
        self.v = {}
        self.rows = {}
        self.locks = ()
        self.scale = lcm(i.budget.denominator, *(h.denominator for h in i.holding.values()),
                         *(a.pre_cost.denominator for a in i.activities.values() if a.pre_cost is not None))
        self.cost = gp.LinExpr()
        self.totals = defaultdict(gp.LinExpr)
        self.otd, self.bd = {}, {}
        self.sequence = zero_order(i)
        self.by_node = defaultdict(list)
        for s in sorted(i.states):
            self.by_node[s[0]].append(s)
        self._block("PRE")
        for scenario in sorted(i.scenarios):
            self._block(scenario)
        self.z = self._var(("z",), sum(o.quantity for o in i.orders.values()))
        self.b = self._var(("b",), sum(o.quantity*(len(i.post_days)-o.due) for o in i.orders.values()))
        for w in sorted(i.scenarios):
            self._row(("floor", w), self.z <= self.otd[w])
            self._row(("ceiling", w), self.b >= self.bd[w])
        self.model.setObjective(self.z, GRB.MAXIMIZE)
        self.model.update()

    def _var(self, key, ub):
        require(key not in self.v and 0 <= ub < 2**53, "duplicate key or unsafe bound")
        x = self.model.addVar(vtype=GRB.INTEGER, lb=0, ub=ub, name=f"{key[0]}_{len(self.v)}")
        self.v[key] = x
        return x

    def _row(self, key, expr):
        require(key not in self.rows, "duplicate row")
        self.rows[key] = self.model.addConstr(expr, name=f"{key[0]}_{len(self.rows)}")

    def _fee(self, price):
        ticks = price*self.scale
        require(int(ticks) == ticks and 0 <= ticks < 2**53, "unsafe cost scaling")
        return int(ticks)

    def _block(self, w):
        i = self.data.inst
        pre = w == "PRE"
        days = (*i.pre_days, 0) if pre else i.post_days
        caps = i.pre_caps if pre else i.scenarios[w].post_caps
        totals = i.pre_totals if pre else i.post_totals
        stock = {s: gp.LinExpr() if pre else gp.LinExpr(self.v["I", "PRE", 0, s]) for s in sorted(i.states)}
        arrivals = defaultdict(Counter)
        if not pre:
            for lot in i.opening_lots:
                stock[lot.state] += lot.quantity
            for lot in i.history:
                arrivals[lot.day][lot.state] += lot.quantity
            # Nonnegative day-zero arrivals, so the arrival check also bounds opening stock.
        daily = defaultdict(gp.LinExpr)
        limits = {}
        active = defaultdict(dict)
        for a in i.activities.values():
            for t in i.start_days(a.id, "PRE" if pre else "POST"):
                slots = {}
                for r, q in a.uses:
                    receipt = self.data.clock == RECEIPT and r in self.data.procurement
                    day = t + a.lead if receipt else t
                    calendar = self.data.receipt_pre if pre and receipt else caps
                    limit = calendar[r][day-days[0]]
                    slots[day, r] = (q, limit)
                x = self._var(("x", w, t, a.id), min(n//q for q, n in slots.values()))
                active[t][a.id] = x
                for slot, (q, limit) in slots.items():
                    daily[slot] += q*x
                    limits[slot] = limit
                    self.totals[w, slot[1]] += q*x
                if pre:
                    self.cost += self._fee(a.pre_cost)*x
                if a.lead:
                    for s, q in a.outputs:
                        arrivals[t+a.lead][s] += q*x
        for slot, use in daily.items():
            self._row(("day", w, *slot), use <= limits[slot])
        for r, n in totals.items():
            if self.totals[w, r].size():
                self._row(("total", w, r), self.totals[w, r] <= n)
        if not pre:
            for r, n in self.data.lifetime.items():
                self._row(("contract", w, r), self.totals["PRE", r] + self.totals[w, r] <= n)
            for j, p in enumerate(i.plan):
                used = gp.quicksum(active[p.day].get(k, 0) for k in p.activities)
                self._row(("plan", w, j), used <= p.quantity if i.plan_mode == "UPPER" else used == p.quantity)
        self.otd[w], self.bd[w] = gp.LinExpr(), gp.LinExpr()
        for t in days:
            # Maintain linear expressions between daily closes. Only increases can break upper bounds.
            node = {n: gp.quicksum(stock[s] for s in ss) for n, ss in self.by_node.items()}
            for s, val in arrivals[t].items():
                stock[s] += val
                node[s[0]] += val
            if arrivals[t] or (not pre and t == 0):
                for s in stock if t == 0 and not pre else arrivals[t]:
                    self._row(("receipt", w, t, s), stock[s] <= i.state_caps[s])
                for n in sorted(node if not pre and t == 0 else {s[0] for s in arrivals[t]}):
                    self._row(("slots", w, t, n), node[n] <= i.node_caps[n])
            for aid in self.sequence:
                if aid not in active[t]:
                    continue
                a, x = i.activities[aid], active[t][aid]
                for s, q in a.inputs:
                    stock[s] -= q*x
                    node[s[0]] -= q*x
                    self._row(("take", w, t, aid, s), stock[s] >= 0)
                for s, q in a.outputs:
                    stock[s] += q*x
                    node[s[0]] += q*x
                    self._row(("put", w, t, aid, s), stock[s] <= i.state_caps[s])
                for n in sorted({s[0] for s, _ in a.outputs}):
                    self._row(("instant", w, t, aid, n), node[n] <= i.node_caps[n])
            # Positive-lead starts and deliveries only withdraw. Closing LB enforces joint availability.
            for aid, x in active[t].items():
                a = i.activities[aid]
                if a.lead:
                    for s, q in a.inputs:
                        stock[s] -= q*x
            if not pre:
                for o in i.orders.values():
                    if t < o.release:
                        continue
                    y = self._var(("y", w, t, o.id), o.quantity)
                    stock[o.shipment] -= y
                    u = self._var(("U", w, t, o.id), o.quantity)
                    prev = o.quantity if t == o.release else self.v["U", w, t-1, o.id]
                    self._row(("order", w, t, o.id), u+y == prev)
                    if t <= o.due:
                        self.otd[w] += y
                    if t >= o.due:
                        self.bd[w] += u
            for s, balance in stock.items():
                allowed = not pre or t < 0 or s in i.terminal.allowed
                end = self._var(("I", w, t, s), i.state_caps[s] if allowed else 0)
                self._row(("flow", w, t, s), end == balance)
                stock[s] = gp.LinExpr(end)
                if pre and t < 0 and s in i.holding:
                    self.cost += self._fee(i.holding[s])*end
        if pre:
            p = i.terminal
            g = gp.quicksum(stock[s] for s in sorted(p.shared))
            m = gp.quicksum(stock[s] for s in sorted(p.modules))
            if p.min_shared:
                self._row(("minG",), g >= p.min_shared)
            if p.min_modules:
                self._row(("minM",), m >= p.min_modules)
            if p.fixed_shared is not None:
                self._row(("fixG",), g == p.fixed_shared)
            if p.fixed_total is not None:
                self._row(("fixTotal",), g+m == p.fixed_total)
            self._row(("budget",), self.cost <= self._fee(i.budget))

    def _advance(self, certified_value):
        """Internal transition. Public controllers validate predecessor evidence first."""
        require(len(self.locks) < 2 and type(certified_value) is int, "invalid lock")
        if not self.locks:
            self._row(("lockOTD",), self.z == certified_value)
            self.model.setObjective(self.b, GRB.MINIMIZE)
        else:
            self._row(("lockBD",), self.b == certified_value)
            self.model.setObjective(self.cost, GRB.MINIMIZE)
        self.locks += (certified_value,)
        self.model.update()
