# WP5g — completed cross-method sharing replay, 3 December 2026

Executable and fixed design: replay.py at commit 667229f639a014e5a75fb3357e1da0e6693474aa. All three original reference hashes and WP5f baseline archives checked by the production script. Source for this record: user-supplied console transcript Pasted text(20261203-140611).txt, lines 181–228, reporting the completed production run and CSV outputs. Raw paths, curves, CSVs and manifest remain on the execution host (~/praise/wp5g_cross_method_v1); this is a transcription of the reported results, not a new independent execution or raw-file hash audit. No tuning or additional sharing levels. Preserve all results.

## aggregate.csv (reported)
```csv
reference,eta,mean_regret,mean_pcs
historical,0.0,0.002743036067016061,0.8695512820512821
historical,0.5,0.0020813360991499665,0.8810897435897436
historical,1.0,0.003536335854499319,0.7935897435897435
fresh,0.0,0.0019538420619725403,0.6282051282051282
fresh,0.5,0.0009236980710344895,0.6467948717948718
fresh,1.0,0.002383925391634753,0.6115384615384616
cmms,0.0,0.0020767987179487143,0.864423076923077
cmms,0.5,0.0018889560897435867,0.8671153846153846
cmms,1.0,0.008040569871794861,0.6148076923076923
```

## contrasts.csv (reported)
```csv
reference,eta,mean_difference,lo_bonf,hi_bonf,lo95,hi95
historical,0.5,-0.0006616999678660949,-0.0011871803077260123,-0.00018403744822719666,-0.0010513433457771657,-0.00030281051881404363
historical,1.0,0.0007932997874832574,0.0002798160558891659,0.0012874828814608914,0.0003943195820480705,0.0011830549929856388
fresh,0.5,-0.001030143990938051,-0.0015316818452370052,-0.0006117228363561057,-0.0013691937016285347,-0.0006846074671452135
fresh,1.0,0.0004300833296622126,-9.267757470043292e-05,0.0009464121876345589,2.3609941300320767e-05,0.0008099964181489108
cmms,0.5,-0.000187842628205128,-0.0005339447702991448,0.00013207841613247865,-0.00044919915064102516,5.392204326923092e-05
cmms,1.0,0.005963771153846147,0.005284151923076918,0.0065834868255876,0.005481761794871788,0.0064113187660256345
```

## audit.csv (reported)
```csv
reference,eta,trajectories,terminals,score_checks,mean_error,covariance_error,target_error,independent_score_error,envelope_score_error,wp5f_exact_regression
historical,0.0,240,3120,7200,3.608224830031759e-16,1.214306433183765e-17,1.6653345369377348e-16,6.938893903907228e-18,3.642919299551295e-17,True
historical,0.5,240,3120,7200,8.881784197001252e-16,4.0657581468206416e-17,4.440892098500626e-16,0.0,5.941427905220564e-17,False
historical,1.0,240,3120,7200,1.609823385706477e-15,2.7755575615628914e-17,9.43689570931383e-16,0.0,4.8138576458356397e-17,False
fresh,0.0,240,3120,7200,4.996003610813204e-16,1.0408340855860843e-17,2.220446049250313e-16,6.938893903907228e-18,6.548581121812447e-17,True
fresh,0.5,240,3120,7200,1.5265566588595902e-15,3.3393426912553537e-17,7.494005416219807e-16,0.0,5.811323644522304e-17,False
fresh,1.0,240,3120,7200,1.887379141862766e-15,3.469446951953614e-17,8.881784197001252e-16,0.0,1.249000902703301e-16,False
cmms,0.0,400,5200,17220,1.4432899320127035e-15,5.551115123125783e-17,5.828670879282072e-16,6.938893903907228e-18,7.979727989493313e-17,True
cmms,0.5,400,5200,17220,2.6645352591003756e-15,1.196959198423997e-16,1.1102230246251565e-15,0.0,1.3140530330524314e-16,False
cmms,1.0,400,5200,17220,4.274358644806853e-15,1.1102230246251565e-16,2.6645352591003757e-15,0.0,2.658463726934457e-16,False
```

The False regression flag for nonzero sharing means the zero-sharing regression is not applicable, not that a test failed. 2,640 trajectories, 34,320 checkpoint recommendations and 94,860 scalar-envelope acquisition-score checks. All zero-sharing trajectories, recommendations, regret and PCS exactly reproduce WP5f joint-KG baseline. Maximum checked posterior mean discrepancy 4.2744e-15, covariance discrepancy 1.1970e-16, target mean discrepancy 2.6645e-15, envelope discrepancy 2.6585e-16. Checks sampled at specified checkpoints on first repeat per start; not all action scores independently checked.

## Interpretation
Only assumed centered factor sharing changes; marginal covariance and joint prior covariance of finite method means are preserved. Partial sharing reduces aggregate regret 24.1%, 52.7%, 9.0%; adjusted intervals exclude zero for historical and fresh. Full sharing increases regret 28.9%, 22.0%, 287.2%; adjusted intervals exclude zero for historical and CMMS. All PCS point estimates favor partial sharing versus zero and disfavor full sharing versus zero. Six paired contrasts use start-stratified 2,000-draw percentile bootstrap, individual 99.1667% intervals for approximate 95% familywise coverage. Conditional on the fixed references, not independent-domain confirmation. Neither optimal eta nor true covariance identified; no inference of equivalence or monotonicity between tested levels. No new simulator or hardware observations. No changes to executable or prior experiments.
