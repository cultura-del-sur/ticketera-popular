---
id: 5
type: story
title: Each performance has one or more price categories
parent: epic-price-categories-dashboard
covers: [R6, R1]
after: [4]
assignee: limonrojo-nm
status: in-progress
refined: true
hitl: false
risk: medium
---

# Each performance has one or more price categories

[Issue #64](https://github.com/cultura-del-sur/ticketera-popular/issues/64)

Adds named, ordered ARS price categories to performances in place of the base price. They share the performance capacity. The editor and API save valid categories or report field errors. Categories with sales cannot be deleted.

An administrator saves General 10.000 and Jubilados 7.000 on a performance and sees both on its public offer. An empty list, a duplicate name and a zero amount each show a field error.
