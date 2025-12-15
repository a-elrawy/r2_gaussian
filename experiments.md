## Experiments (5k iters, 0_chest_cone)

Metrics from `eval/iter_005000` and `total_points.txt`.

| Run | psnr3d | ssim3d | psnr2d | ssim2d | Gaussians |
| --- | --- | --- | --- | --- | --- |
| baseline_orig | 31.503 | 0.8753 | 44.936 | 0.9870 | 67,113 |
| new_error_dens_5k | 31.108 | 0.8669 | 44.573 | 0.9881 | 48,903 |
| abl_error5e5_prune500 | 31.140 | 0.8687 | 44.526 | 0.9860 | 49,660 |
| abl_error1e4_prune500_dmin2e5 | 31.130 | 0.8676 | 44.553 | 0.9830 | 48,875 |
| abl_error5e5_budget800k | 31.128 | 0.8671 | 44.543 | 0.9863 | 49,415 |
| abl_error1e4_grad3e5 | 31.127 | 0.8677 | 44.595 | 0.9839 | 48,934 |
| abl_hybrid_sched_5k (alpha_end=0.2) | 31.092 | 0.8680 | 44.745 | 0.9867 | 48,919 |
| abl_hybrid_tuned_5k (alpha_end=0.3, bump=2e-5, budget 800k) | 31.121 | 0.8672 | 44.362 | 0.9842 | 48,917 |
| abl_hybrid_bump_5k (alpha_end=0.4, bump=3e-5, screen/scale) | 31.138 | 0.8646 | 44.190 | 0.9871 | 48,537 |
| abl_hybrid_alpha35_bump2e5_no_prune_5k | 31.149 | 0.8679 | 44.535 | 0.9872 | 49,021 |
| abl_hybrid_err5e5_end3e5_alpha25_5k | 31.121 | 0.8691 | 44.652 | 0.9878 | 49,681 |
| abl_hybrid_budget800k_bump2e5_alpha35_5k | 31.117 | 0.8674 | 44.466 | 0.9849 | 48,884 |
| abl_hybrid_alpha30_bump2e5_5k | 31.115 | 0.8700 | 44.631 | 0.9815 | 48,985 |
| abl_hybrid_ema_bump_5k | 31.129 | 0.8685 | 44.315 | 0.9832 | 48,912 |
| abl_hybrid_ema_alpha40_bump2e5_5k | 31.129 | 0.8685 | 44.470 | 0.9834 | 48,895 |
| abl_hybrid_ema_alpha40_bump2e5_budget800k_5k | 31.127 | 0.8683 | 44.492 | 0.9827 | 48,892 |
| abl_contrib_safe_5k | 31.125 | 0.8693 | 44.516 | 0.9808 | 48,884 |
| abl_contrib_relaxed_alpha45_5k | 31.121 | 0.8693 | 44.482 | 0.9808 | 50,004 |
| quality_push_5k | 31.128 | 0.8684 | 44.476 | 0.9833 | 48,883 |
| lenient_prune_5k | 31.128 | 0.8683 | 44.557 | 0.9826 | 48,883 |

