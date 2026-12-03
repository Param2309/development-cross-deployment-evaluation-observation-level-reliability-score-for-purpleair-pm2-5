"""Supplement S9: 10-trial Optuna sensitivity analysis of the HGB hyperparameters (training dataset only).

Search space: learning_rate 0.02-0.15 (logarithmic), max_iter 100-500, max_leaf_nodes in {7, 15, 31, 63}, l2_regularization 0-10.
Objective: equal-weight mean leave-one-site-out ROC-AUC over the 12 held-out sites. TPE sampler, seed 42; model seed 42; automatic early stopping and the
remaining scikit-learn defaults are kept. No external dataset is read. The same LOSO objective is used to search and to compare, so the best value is a
sensitivity result and not an unbiased estimate of performance. The search does not select the configuration of the main analysis.
Outputs: results/tables/optuna_trials.csv, optuna_site_level_fixed_vs_best.csv, optuna_summary.json
"""
import json

import numpy as np
import optuna
import pandas as pd
from sklearn.metrics import roc_auc_score

from purpleair_reliability import config as cfg
from purpleair_reliability.data import load_training
from purpleair_reliability.metrics import eligible
from purpleair_reliability.models import hgb

N_TRIALS = 10
FIXED = dict(learning_rate=0.06, max_iter=250, max_leaf_nodes=31, l2_regularization=1.0)


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    D = load_training()
    assert len(D) == 157085 and D.site.nunique() == 12
    X, y = D[["PA", "RH"]].values, D.y.values
    sites = sorted(D.site.unique())
    folds = {s: (D.site == s).values for s in sites}
    elig = [s for s in sites if eligible(D[folds[s]])]
    assert len(elig) == 12

    def loso(p):
        out = {}
        for s in sites:
            te = folds[s]
            m = hgb(**p).fit(X[~te], y[~te])
            out[s] = roc_auc_score(y[te], m.predict_proba(X[te])[:, 1])
        return out

    fixed = loso(FIXED)
    fixed_mean = float(np.mean([fixed[s] for s in elig]))

    def objective(trial):
        p = dict(learning_rate=trial.suggest_float("learning_rate", 0.02, 0.15, log=True), max_iter=trial.suggest_int("max_iter", 100, 500),
                 max_leaf_nodes=trial.suggest_categorical("max_leaf_nodes", [7, 15, 31, 63]), l2_regularization=trial.suggest_float("l2_regularization", 0.0, 10.0))
        r = loso(p)
        trial.set_user_attr("site_auc", {str(k): v for k, v in r.items()})
        return float(np.mean([r[s] for s in elig]))

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=cfg.SEED))
    study.optimize(objective, n_trials=N_TRIALS)
    T = pd.DataFrame([dict(trial=t.number + 1, **t.params, mean_loso_auc=t.value) for t in study.trials])
    T.to_csv(cfg.TABLES / "optuna_trials.csv", index=False)
    best = study.best_trial
    S = pd.DataFrame({"site": sites, "fixed": [fixed[s] for s in sites], "optuna_best": [best.user_attrs["site_auc"][str(s)] for s in sites]})
    S["difference_optuna_minus_fixed"] = S.optuna_best - S.fixed
    S.to_csv(cfg.TABLES / "optuna_site_level_fixed_vs_best.csv", index=False)
    summary = dict(fixed_config=FIXED, fixed_mean_loso_auc=fixed_mean, best_trial=best.number + 1, best_config={k: best.params[k] for k in FIXED},
                   best_mean_loso_auc=best.value, difference_best_minus_fixed=best.value - fixed_mean, trial_min=float(T.mean_loso_auc.min()), trial_max=float(T.mean_loso_auc.max()),
                   n_trials=N_TRIALS, sampler="TPESampler(seed=42)", sites_improved=int((S.difference_optuna_minus_fixed > 0).sum()),
                   sites_worsened=int((S.difference_optuna_minus_fixed < 0).sum()), max_abs_site_change=float(S.difference_optuna_minus_fixed.abs().max()),
                   data="training dataset only (157,085 observations); no external dataset read")
    json.dump(summary, open(cfg.TABLES / "optuna_summary.json", "w"), indent=2)
    pd.set_option("display.width", 200)
    print(T.round(4).to_string(index=False)); print(json.dumps(summary, indent=2)); print(S.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
