# R04 exploratory trajectory candidate reuse
Literature: https://doi.org/10.1371/journal.pcbi.1002302 ; https://www.pnas.org/content/pnas/111/22/E2301.full.pdf ; https://doi.org/10.1007/s11047-022-09934-x ; https://doi.org/10.1145/3583133.3596305 ; https://doi.org/10.1002/ecm.1557 . Selection bias and path diversity motivate controls. R01-R03 inherited from conversation; R03 local evidence source inspected, zip SHA matches e1abeffe71693e8a64a0e69f2949203e0e6a2e7bd7a0b29dac6e2045cc365f04. No fresh fixed read of R01-R03 this round.
Actual NumPy run 60 seeds 4000..4059, 4 worlds, 2 non-equivalent grammars, 8 lineages x16 evaluations, 61440 recorded proposals, 960 extraction rows. 2400 IID Gaussian six features, hidden pair tanh product, noise .01, amplitudes .004/.001/0/.004, drift flips at 1600. 800 dev/confirm/test each. Grammar product tanh product vs centered positive conjunction. Both extractors share same search; winner modal terminal vs full unique attempted maximum dev score. Implementation precomputes all 30 fitness values per cell, so equal proposal counts not actual exclusive compute budget; no extra unvisited candidates used in extraction. Common reconstruction signed product sign; ablation signed single sign RMS matched (not turnover matched). Confirm net >1bp, cost 1bp per unit change, no terminal liquidation. Results correct/accepted/test bp/ablate bp:
strong product winner 30 36 5.051 -0.897
strong product full 56 56 10.311 -1.489
strong conjunction winner 16 28 2.885 -0.768
strong conjunction full 30 41 5.298 -1.008
weak product winner 8 20 -0.218 -0.289
weak product full 8 18 -0.6 -0.402
weak conjunction winner 5 17 -0.218 -0.343
weak conjunction full 5 18 -0.304 -0.491
null product winner 0 18 -0.514 -0.445
null product full 0 17 -0.663 -0.511
null conjunction winner 0 18 -0.3 -0.352
null conjunction full 0 15 -0.601 -0.405
drift product winner 30 36 -7.18 -0.918
drift product full 56 56 -12.682 -1.442
drift conjunction winner 16 28 -3.653 -0.715
drift conjunction full 30 41 -7.046 -1.011
Full improves strong recovery but worsens reversal losses, weak and null not solved. Full is global best among visited candidates, not actual path attribution. No CI, prereg, independent cold review, causal identification or real market inference. Raw evidence local R04-evidence.zip SHA256 0305dd55a982cd75dd1ead50673edad96cf2878dcf529d10057642cd7f98accc (run.py,data.npz,rows.json,traces.json,summary.txt), not uploaded to GitHub. No PRD/frozen/real orders/Dot instructions.