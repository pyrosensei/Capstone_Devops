# ModelWatch execution evidence

- Local Linux Python 3.11 trained the classifier and ran the API. The held-out evaluation used 2,000 rows. The healthy scenario found no inputs exceeding both drift thresholds. The drift batch flagged amount and transaction frequency. The degraded batch F1 was 0.0 against a reference F1 of 0.24 and no features met the drift rule.
- Local unit/API tests passed 16 checks with 96% statement coverage, including operator permissions and the effect of a stored policy.
- The GitHub backup branch preserves DevPlane at revision `1d51fd8`.
