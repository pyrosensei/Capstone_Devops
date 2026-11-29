# Single-speaker demonstration

**0:00–1:00** “A fraud detector learns from past transactions. If spending patterns change, its training examples may stop representing today’s traffic. SignalTrace helps separate a change in traffic from a measured drop in detection.”

**1:00–2:00** Point to Model Information. “These transactions are synthetic. We fit a scaler and logistic regression on 6,000 rows. A separate 2,000 rows tell us how it performed before the monitored batches.”

**2:00–5:00** Run Healthy, Drift and Degradation in order. “In the second batch, spending and frequency change. That warning is about the inputs. The third batch keeps the same input generator but changes the way synthetic fraud happens. Its known labels let us measure the drop. This is why we separate drift from accuracy.”

**5:00–6:15** Download the healthy CSV, upload it, then try an unlabeled CSV by removing the last column. Point out the unavailable accuracy message. Score one transaction and reset the Demo Lab.

**6:15–8:45** Show the architecture and deployment evidence. Explain which revision is running and which checks executed. If running a live rollout demo, use separate browser tabs so the product remains available.

**8:45–10:00** Recap the three monitoring signals and the limits of synthetic evaluation. Mention that a production system needs verified labels, representative business data, and thresholds chosen for the cost of missed fraud versus false alarms.
