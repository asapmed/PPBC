.bail on
.mode csv
.import data/medical/atlas.csv atlas
.import data/medical/brats_centralized.csv centralized
.import data/medical/brats_fedavg.csv fedavg
.import data/medical/diagnostics.csv diagnostics
.import data/medical/hierarchy.csv hierarchy
.import data/medical/brats_weights.csv weights
.headers on
.mode list
.print ATLAS: exchanges to Dice ~0.71
WITH costs AS (
  SELECT method, rounds_to_threshold_approx * exchanges_per_round AS exchanges FROM atlas
)
SELECT method, exchanges,
       round(100.0 * (1.0 - 1.0 * exchanges /
             (SELECT exchanges FROM costs WHERE method = 'FedAvg')), 1) AS saved_percent
FROM costs;

.print BraTS: captured points, epochs for centralized and rounds for FedAvg
SELECT epoch, tc, wt, et, reported_mean FROM centralized ORDER BY CAST(epoch AS INTEGER);
SELECT round, reported_mean FROM fedavg ORDER BY CAST(round AS INTEGER);
.print BraTS: T1 and checkpoint diagnostics (distinct protocols)
SELECT * FROM diagnostics;

.print BraTS: selected-client weights in the three excluded runs
SELECT theta, iter_k, n_clients, selected_weight_in_run,
       1.0 / n_clients AS expected_weight,
       selected_weight_in_run * n_clients AS excess_factor
FROM weights;

.print Two servers: mean of four validation Dice scores at round 150
SELECT scheme, brats_alpha, atlas_alpha, stem_init,
       printf('%.5f', (brats_on_brats + atlas_on_atlas + brats_on_atlas + atlas_on_brats) / 4.0) AS mean_dice
FROM hierarchy ORDER BY scheme, stem_init, CAST(brats_alpha AS REAL);
