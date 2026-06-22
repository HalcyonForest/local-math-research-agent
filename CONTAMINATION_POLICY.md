# CONTAMINATION_POLICY.md

## Purpose

Benchmark contamination can make an agent look stronger than it is.

This project treats contamination as a first-class evaluation risk.

## Rules

1. Never train or tune on hidden/test labels.
2. Never use public solutions when evaluating benchmark capability.
3. Log all task IDs used in experiments.
4. Separate development, validation, and held-out evaluation.
5. Use custom private tasks when possible for scaffold iteration.
6. Avoid web search if the benchmark prohibits it or if it would expose task solutions.
7. When web search is allowed, log that it was allowed.
8. Record whether benchmark tasks are public.
9. Record contamination risk in every evaluation report.
10. Use contamination_guard for benchmark setup and evaluation review.

## Contamination risk levels

### Low

Private or locally generated tasks with no public solutions.

### Medium

Public benchmark tasks without easily searchable solutions.

### High

Public benchmark tasks with many published solutions, writeups, discussions, or code.

## Required contamination assessment

Every evaluation must answer:

- Are task inputs public?
- Are labels/answers public?
- Are solutions searchable?
- Was web search allowed?
- Was retrieval allowed?
- Were task IDs previously used for tuning?
- Is this dev, validation, or held-out?
- What is the contamination risk?
