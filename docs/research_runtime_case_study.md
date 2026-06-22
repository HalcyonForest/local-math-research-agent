# Research Runtime Case Study

This is a deterministic smoke/demo trace from the tiny CSV fixture, not a real
external benchmark result. It exists to show the intended data-research runtime
shape before running DAEval/InfiAgent/DataBench-style dev20/dev50 subsets.

## Task

Question:

```text
What is the total revenue in orders.csv?
```

CSV file:

```text
order_id,customer_id,product,revenue
101,1,A,100
102,1,B,80
103,2,A,40
104,3,C,250
105,4,B,70
106,5,C,300
```

Target answer is used only after runtime execution for scoring.

## Schema and Statistics Artifacts

The runtime first builds target-free dataset artifacts:

```json
{
  "artifact_type": "DatasetSchemaArtifact",
  "file_name": "orders.csv",
  "row_count": 6,
  "columns": ["order_id", "customer_id", "product", "revenue"],
  "dtypes": {
    "order_id": "numeric",
    "customer_id": "numeric",
    "product": "categorical",
    "revenue": "numeric"
  },
  "likely_keys": ["order_id"]
}
```

The paired stats artifact marks `revenue` as numeric and records min/max/mean.

## Analysis Plan

For `data_research_runtime`, the runtime adds a deterministic plan artifact
before asking the model for code:

```json
{
  "artifact_type": "AnalysisPlanArtifact",
  "relevant_columns": {
    "orders.csv": ["revenue"]
  },
  "planned_operations": ["aggregate_sum"],
  "sanity_checks": [
    "confirm referenced columns exist",
    "check missing values before aggregation",
    "compare aggregate against row-level values"
  ]
}
```

## Primary Analysis Code

The model-generated primary code is executed locally:

```python
import pandas as pd
orders = pd.read_csv('orders.csv')
print('Final answer:', int(orders['revenue'].sum()))
```

Primary result:

```text
Final answer: 840
```

## Independent Verification

The research runtime asks for an independent recomputation and executes it as a
second tool call:

```python
import pandas as pd
orders = pd.read_csv('orders.csv')
answer = sum(int(x) for x in orders['revenue'].tolist())
print('Final answer:', answer)
```

Verification result:

```text
Final answer: 840
```

## Hypothesis Ledger

The runtime records candidates as evidence-carrying hypotheses:

```json
[
  {
    "candidate_answer": "840",
    "source": "primary_analysis_code",
    "evidence_artifact_ids": ["analysis_result:primary"],
    "verifier_status": "verified",
    "contradiction_count": 0
  },
  {
    "candidate_answer": "840",
    "source": "independent_verification_code",
    "evidence_artifact_ids": ["verification:independent_query"],
    "verifier_status": "verified",
    "contradiction_count": 0
  }
]
```

## Evidence Selection

Because primary and independent execution agree, the selector assigns
`multi_support`:

```json
{
  "artifact_type": "EvidenceSelectionArtifact",
  "selected_answer": "840",
  "selected_evidence_ids": [
    "analysis_result:primary",
    "verification:independent_query"
  ],
  "rejected_evidence_ids": [],
  "selection_basis": "primary_and_independent_verification_agree",
  "evidence_tier": "multi_support"
}
```

## Why This Matters

`data_python_tool` stops after one generated code execution. By contrast,
`data_research_runtime` adds a plan, second execution path, hypothesis ledger,
and evidence selector. The key metrics that should distinguish it on real data
benchmarks are:

- `analysis_plan_rate`;
- `independent_verification_rate`;
- `hypothesis_ledger_rate`;
- `evidence_selection_rate`;
- `avg_research_artifact_count`;
- `evidence_tier_counts`.

The next real claim must come from an external dev20/dev50 subset, not this
smoke trace.
