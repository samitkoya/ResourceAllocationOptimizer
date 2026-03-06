"""
Bias Detection Service — Checks every allocation for fairness before
it reaches a human approver.

Metrics computed:
  • Gini coefficient (0 = perfect equality, 1 = total inequality)
  • Demographic Parity Difference (DPD) < 0.1
  • Disparate Impact Ratio (DIR) > 0.8
  • Rural allocation percentage ≥ 25 %

If any threshold is crossed, the allocation is FLAGGED for human review.

AWS Implementation:
-------------------
• Service: Amazon SageMaker Clarify (production).
• This Lambda function calls Clarify for post-training bias analysis:

    import boto3
    clarify = boto3.client('sagemaker')
    clarify.create_processing_job(
        ProcessingJobName='bias-check-<solution_id>',
        AppSpecification={
            'ImageUri': '<clarify-container-uri>',
        },
        ProcessingInputs=[
            {
                'InputName': 'dataset',
                'S3Input': {
                    'S3Uri': 's3://bucket/allocations.csv',
                    'LocalPath': '/opt/ml/processing/input',
                    'S3DataType': 'S3Prefix',
                    'S3InputMode': 'File'
                }
            }
        ],
        ProcessingOutputConfig={
            'Outputs': [{
                'OutputName': 'bias_report',
                'S3Output': {
                    'S3Uri': 's3://bucket/bias-reports/',
                    'LocalPath': '/opt/ml/processing/output',
                    'S3UploadMode': 'EndOfJob'
                }
            }]
        },
        RoleArn='arn:aws:iam::...:role/SageMakerRole'
    )

• Prototype mode: rule-based computation (no SageMaker needed).
• Bias audit logs are stored in RDS (table: bias_audit_logs).
• If flagged, an SNS notification is sent to the review team:
    sns = boto3.client('sns')
    sns.publish(
        TopicArn='arn:aws:sns:...:bias-alerts',
        Message=f'Solution {solution_id} flagged for bias',
        Subject='Bias Alert'
    )
"""

from decimal import Decimal
from typing import Dict, List

import numpy as np

from backend.models.schemas import (
    AllocationContext,
    BiasMetrics,
    Panchayat,
    Solution,
)


class BiasDetector:
    """
    Rule-based bias detector (prototype).
    In production, integrates with SageMaker Clarify.
    """

    # Thresholds from the design doc
    DPD_THRESHOLD = 0.10   # Demographic Parity Difference
    DIR_THRESHOLD = 0.80   # Disparate Impact Ratio (minimum)
    RURAL_MINIMUM = 0.25   # 25 % rural floor

    def detect(
        self,
        solution: Solution,
        context: AllocationContext,
    ) -> BiasMetrics:
        """
        Compute all bias metrics and flag if any threshold is violated.
        """
        pmap = context.panchayat_map
        allocations = solution.allocations

        gini = self._gini(allocations)
        dpd = self._demographic_parity(allocations, pmap)
        dir_ = self._disparate_impact(allocations, pmap)
        rural_pct = self._rural_percentage(allocations, pmap)
        sc_st_ratio = self._sc_st_equity(allocations, pmap)
        bpl_ratio = self._income_level_equity(allocations, pmap)

        # Equal opportunity difference (simplified: same as DPD for prototype)
        eod = dpd

        flagged = (
            abs(dpd) >= self.DPD_THRESHOLD
            or dir_ < self.DIR_THRESHOLD
            or rural_pct < self.RURAL_MINIMUM * 100
            or sc_st_ratio < 0.15 # Minimum 15% should to high SC/ST areas based on typical demographics
        )

        return BiasMetrics(
            demographic_parity_difference=round(dpd, 4),
            equal_opportunity_difference=round(eod, 4),
            disparate_impact_ratio=round(dir_, 4),
            rural_allocation_percentage=round(rural_pct, 2),
            sc_st_allocation_ratio=round(sc_st_ratio, 4),
            bpl_allocation_ratio=round(bpl_ratio, 4),
            gini_coefficient=round(gini, 4),
            flagged=flagged,
        )

    # ── Metric computations ─────────────────────

    @staticmethod
    def _gini(allocations: Dict[str, Decimal]) -> float:
        """Gini coefficient across all allocations."""
        values = [float(v) for v in allocations.values()]
        if not values or all(v == 0 for v in values):
            return 0.0
        arr = np.array(values, dtype=float)
        arr = np.abs(arr)
        if arr.sum() == 0:
            return 0.0
        arr = np.sort(arr)
        n = len(arr)
        index = np.arange(1, n + 1)
        raw = float(
            (2.0 * np.sum(index * arr) - (n + 1) * np.sum(arr))
            / (n * np.sum(arr))
        )
        return max(0.0, min(1.0, raw))

    @staticmethod
    def _demographic_parity(
        allocations: Dict[str, Decimal],
        pmap: Dict[str, Panchayat],
    ) -> float:
        """
        DPD = |P(allocation | rural) - P(allocation | urban)|

        Measured as the difference in average per-capita allocation
        between rural and urban groups, normalised.
        """
        rural_per_cap: List[float] = []
        urban_per_cap: List[float] = []

        for pid, amount in allocations.items():
            p = pmap.get(pid)
            if not p or p.population <= 0:
                continue
            per_capita = float(amount) / p.population
            if p.rural_classification:
                rural_per_cap.append(per_capita)
            else:
                urban_per_cap.append(per_capita)

        if not rural_per_cap or not urban_per_cap:
            return 0.0  # Can't compute — only one group

        avg_rural = sum(rural_per_cap) / len(rural_per_cap)
        avg_urban = sum(urban_per_cap) / len(urban_per_cap)
        normaliser = max(avg_rural, avg_urban) or 1.0

        return abs(avg_rural - avg_urban) / normaliser

    @staticmethod
    def _disparate_impact(
        allocations: Dict[str, Decimal],
        pmap: Dict[str, Panchayat],
    ) -> float:
        """
        DIR = min(avg_rural, avg_urban) / max(avg_rural, avg_urban)

        Should be > 0.8 (four-fifths rule).
        """
        rural_amounts: List[float] = []
        urban_amounts: List[float] = []

        for pid, amount in allocations.items():
            p = pmap.get(pid)
            if not p:
                continue
            if p.rural_classification:
                rural_amounts.append(float(amount))
            else:
                urban_amounts.append(float(amount))

        if not rural_amounts or not urban_amounts:
            return 1.0  # Perfect parity when only one group

        avg_rural = sum(rural_amounts) / len(rural_amounts)
        avg_urban = sum(urban_amounts) / len(urban_amounts)

        if max(avg_rural, avg_urban) == 0:
            return 1.0

        return min(avg_rural, avg_urban) / max(avg_rural, avg_urban)

    @staticmethod
    def _rural_percentage(
        allocations: Dict[str, Decimal],
        pmap: Dict[str, Panchayat],
    ) -> float:
        """Percentage of total allocation going to rural panchayats."""
        total = sum(float(v) for v in allocations.values())
        if total <= 0:
            return 0.0
        rural_total = sum(
            float(v)
            for pid, v in allocations.items()
            if pmap.get(pid) and pmap[pid].rural_classification
        )
        return (rural_total / total) * 100.0

    @staticmethod
    def _sc_st_equity(
        allocations: Dict[str, Decimal],
        pmap: Dict[str, Panchayat],
    ) -> float:
        """
        Calculates the proportion of total funds going to panchayats 
        with significant SC/ST populations (>30%).
        """
        total = sum(float(v) for v in allocations.values())
        if total <= 0:
            return 0.0
        
        sc_st_total = 0.0
        for pid, amt in allocations.items():
            p = pmap.get(pid)
            if p and p.population > 0:
                sc_st_pct = (p.demographics.sc_population + p.demographics.st_population) / p.population
                if sc_st_pct > 0.30:  # 30% threshold
                    sc_st_total += float(amt)
        return sc_st_total / total

    @staticmethod
    def _income_level_equity(
        allocations: Dict[str, Decimal],
        pmap: Dict[str, Panchayat],
    ) -> float:
        """
        Calculates proportion of funds going to BPL (Below Poverty Line) panchayats.
        """
        total = sum(float(v) for v in allocations.values())
        if total <= 0:
            return 0.0
            
        bpl_total = sum(
            float(v)
            for pid, v in allocations.items()
            if pmap.get(pid) and pmap[pid].demographics.income_level.value == 'bpl'
        )
        return bpl_total / total
