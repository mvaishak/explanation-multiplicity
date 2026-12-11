"""Post-confirmatory diagnostics from immutable Phase 3 archives."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import t

from multiplicity_pilot.core import synthetic_draw
from multiplicity_pilot.phase3 import nuisance_draw
from multiplicity_pilot.phase3_stop4b_verify import raw_ig, scores, universe


ROOT = Path("results/multiplicity_phase3_confirm")
OUT = Path("results/multiplicity_phase3_stop4b_diagnostics")
FAMILIES = ("linear", "interaction", "nuisance")
METRIC_TOL = 1e-9
TAU = 1e-6


def describe(values):
    a = np.asarray(values, dtype=float)
    return {"n": int(len(a)), "mean": float(a.mean()), "min": float(a.min()),
            "q25": float(np.quantile(a, .25)), "median": float(np.median(a)),
            "q75": float(np.quantile(a, .75)), "max": float(a.max())}


def paired(values):
    a = np.asarray(values, dtype=float)
    out = describe(a)
    margin = float(t.ppf(.975, len(a) - 1) * a.std(ddof=1) / np.sqrt(len(a)))
    out.update(ci95=[out["mean"] - margin, out["mean"] + margin],
               sd_ddof1=float(a.std(ddof=1)), positive=int(np.sum(a > 0)),
               negative=int(np.sum(a < 0)), zero=int(np.sum(a == 0)))
    return out


def assert_saved(actual, saved, label):
    if abs(float(actual) - float(saved)) > METRIC_TOL:
        raise AssertionError(f"{label}: saved={saved}, recomputed={actual}")


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(line) for line in (ROOT / "synthetic/replicates.jsonl").read_text().splitlines()]
    credit = [json.loads(line) for line in (ROOT / "credit/replicates.jsonl").read_text().splitlines()]
    assert len(rows) == 200 and len(credit) == 20
    vectors = {"linear": universe(3)[1], "interaction": universe(4)[1]}
    vectors["nuisance"] = vectors["interaction"]
    manifest = json.loads((ROOT / "risk/manifest.json").read_text())
    population = {}
    for gamma, families in manifest["conditions"].items():
        population[gamma] = {}
        for family, entry in families.items():
            with np.load(ROOT / "risk" / entry["path"], allow_pickle=False) as archive:
                population[gamma][family] = (archive["first"] + archive["second"]) / 2
    x, _, _ = synthetic_draw(31101, 8000, .25)
    z = nuisance_draw(31101, 8000, .25)
    coefficient_rows = []
    nuisance_rows = []
    zero_audit = []
    original_sign_rows = []
    unanimous_rows = []
    example = None
    primary_matched_masks = {}
    for row in rows:
        seed, gamma = row["seed"], row["gamma"]
        with np.load(ROOT / "synthetic" / row["arrays_path"], allow_pickle=False) as a:
            anchor = a["anchor"]
            baseline = a["baseline"]
            baseline_z = float(a["baseline_z"])
            relative = {f:a[f"{f}_eligible"] for f in FAMILIES}
            common_cap = row["fits"]["linear"]["cap_errors"]
            common = {f:np.flatnonzero(a[f"{f}_errors"] <= common_cap) for f in FAMILIES}
            pop = {f:np.flatnonzero(population[str(gamma)][f] <= population[str(gamma)][f].min() + .02)
                   for f in FAMILIES}
            intersect = {f:np.intersect1d(relative[f], pop[f]) for f in FAMILIES}
            sets = {"relative": relative, "common": common, "population": pop,
                    "intersection": intersect}
            for policy, members in sets.items():
                predictions = {}
                keeps = {}
                conditioned_sizes = {}
                for family in FAMILIES:
                    ids = members[family]
                    pred = scores(vectors[family][ids], family, x,
                                  z if family == "nuisance" else None) >= 0
                    predictions[family] = pred
                    keeps[family] = pred == anchor[None, :]
                    conditioned_sizes[family] = keeps[family].sum(axis=0)
                matched = np.logical_and.reduce([conditioned_sizes[f] > 0 for f in FAMILIES])
                assert int(matched.sum()) == row["reports"][policy]["coverage_count"]
                if policy == "relative":
                    primary_matched_masks[seed, gamma] = matched
                for family in FAMILIES:
                    ids = members[family]
                    coeff = vectors[family][ids]
                    keep = keeps[family]
                    for feature in (1, 2):
                        signs = coeff[:, feature]
                        positive = signs > 0
                        negative = signs < 0
                        pos_cond = (keep & positive[:, None]).sum(axis=0)
                        neg_cond = (keep & negative[:, None]).sum(axis=0)
                        coefficient_rows.append({
                            "seed":seed,"gamma":gamma,"policy":policy,"family":family,
                            "feature":feature,"eligible":len(ids),
                            "positive":int(positive.sum()),"negative":int(negative.sum()),
                            "zero":int(np.sum(signs == 0)),
                            "min_coefficient":int(signs.min()) if len(signs) else None,
                            "max_coefficient":int(signs.max()) if len(signs) else None,
                            "conditioned_opposing_points_all":int(np.sum((pos_cond > 0) & (neg_cond > 0))),
                            "conditioned_opposing_points_matched":int(np.sum(matched & (pos_cond > 0) & (neg_cond > 0)))})
                    saved = row["reports"][policy][family]
                    if family in ("linear", "nuisance"):
                        scale = a[f"{family}_scale"][ids]
                        safe_scale = np.where(scale == 0, 1, scale)
                        for feature in (1, 2):
                            attribution = (coeff[:, feature] / safe_scale)[:, None] * (
                                x[:, feature - 1] - baseline[feature - 1])[None, :]
                            positive_attr = attribution > TAU
                            negative_attr = attribution < -TAU
                            zero_attr = np.abs(attribution) <= TAU
                            for sign, mask in (("positive", positive_attr),
                                               ("negative", negative_attr),
                                               ("near_zero", zero_attr)):
                                full_fraction = float(mask.mean())
                                cond_counts = (mask & keep).sum(axis=0)
                                conditioned_fraction = float(np.mean(
                                    cond_counts[matched] / conditioned_sizes[family][matched]))
                                original_sign_rows.append({"seed":seed,"gamma":gamma,"policy":policy,
                                    "family":family,"feature":feature,"sign":sign,
                                    "full_fraction":full_fraction,
                                    "conditioned_matched_fraction":conditioned_fraction,
                                    "matched_denominator":int(matched.sum())})
                                if sign == "near_zero":
                                    assert_saved(full_fraction,
                                      saved["unconditional_full_zero_features"][feature - 1],
                                      f"seed={seed},gamma={gamma},policy={policy},{family},feature={feature},full_zero")
                                    assert_saved(conditioned_fraction,
                                      saved["conditioned_matched_zero_features"][feature - 1],
                                      f"seed={seed},gamma={gamma},policy={policy},{family},feature={feature},conditioned_zero")
                    for mode in ("unconditional_full", "unconditional_matched", "conditioned_matched"):
                        for metric in ("pair", "existential"):
                            value = saved[f"{mode}_{metric}"]
                            zero_audit.append({"seed":seed,"gamma":gamma,"policy":policy,
                                               "family":family,"mode":mode,"metric":metric,
                                               "value":value,"is_exact_zero":value == 0,
                                               "undefined":value is None})
                ids = members["nuisance"]
                ncoef = vectors["nuisance"][ids]
                scale = a["nuisance_scale"][ids]
                safe_scale = np.where(scale == 0, 1, scale)
                az = (ncoef[:, 3] / safe_scale)[:, None] * (z - baseline_z)[None, :]
                positive = az > TAU
                negative = az < -TAU
                near_zero = np.abs(az) <= TAU
                keep = keeps["nuisance"]
                cond_n = conditioned_sizes["nuisance"]
                full_n = len(ids)
                full_pos, full_neg, full_zero = (mask.sum(axis=0) for mask in (positive,negative,near_zero))
                cond_pos, cond_neg, cond_zero = ((mask & keep).sum(axis=0) for mask in (positive,negative,near_zero))
                full_pair = 2 * full_pos * full_neg / full_n**2
                full_exist = ((full_pos > 0) & (full_neg > 0)).astype(float)
                full_zero_fraction = full_zero / full_n
                cond_pair = 2 * cond_pos[matched] * cond_neg[matched] / cond_n[matched]**2
                cond_exist = ((cond_pos[matched] > 0) & (cond_neg[matched] > 0)).astype(float)
                cond_zero_fraction = cond_zero[matched] / cond_n[matched]
                unanimous = (predictions["nuisance"].sum(axis=0) == 0) | (
                    predictions["nuisance"].sum(axis=0) == full_n)
                assert int(unanimous.sum()) == row["reports"][policy]["nuisance"]["unanimous_count"]
                saved = row["reports"][policy]["nuisance"]
                for value, name in ((full_pair.mean(),"nuisance_full_pair"),
                                    (full_zero_fraction.mean(),"nuisance_full_zero"),
                                    (cond_pair.mean(),"nuisance_conditioned_matched_pair"),
                                    (cond_zero_fraction.mean(),"nuisance_conditioned_matched_zero")):
                    assert_saved(value,saved[name],f"seed={seed},gamma={gamma},policy={policy},{name}")
                nuisance_rows.append({"seed":seed,"gamma":gamma,"policy":policy,
                    "eligible":full_n,"full_denominator":8000,"matched_denominator":int(matched.sum()),
                    "unanimous_denominator":int(unanimous.sum()),
                    "full_pair":float(full_pair.mean()),"full_existential":float(full_exist.mean()),
                    "full_zero":float(full_zero_fraction.mean()),
                    "conditioned_matched_pair":float(cond_pair.mean()),
                    "conditioned_matched_existential":float(cond_exist.mean()),
                    "conditioned_matched_zero":float(cond_zero_fraction.mean()),
                    "unanimous_pair":float(full_pair[unanimous].mean()),
                    "unanimous_existential":float(full_exist[unanimous].mean()),
                    "unanimous_zero":float(full_zero_fraction[unanimous].mean())})
                if gamma == 2 and policy == "relative":
                    for family in FAMILIES:
                        ids_f = members[family]
                        w = vectors[family][ids_f]
                        if family == "linear" or family == "nuisance":
                            raw1 = w[:, 1, None] * (x[:, 0] - baseline[0])[None, :]
                            raw2 = w[:, 2, None] * (x[:, 1] - baseline[1])[None, :]
                        else:
                            raw1 = (x[:, 0] - baseline[0])[None, :] * (
                                w[:, 1, None] + w[:, 3, None] * (x[:, 1] + baseline[1])[None, :] / 2)
                            raw2 = (x[:, 1] - baseline[1])[None, :] * (
                                w[:, 2, None] + w[:, 3, None] * (x[:, 0] + baseline[0])[None, :] / 2)
                        scales = a[f"{family}_scale"][ids_f]
                        safe = np.where(scales == 0, 1, scales)[:, None]
                        positive_orig = np.stack((raw1/safe > TAU, raw2/safe > TAU), axis=2)
                        negative_orig = np.stack((raw1/safe < -TAU, raw2/safe < -TAU), axis=2)
                        zero_orig = ~(positive_orig | negative_orig)
                        full_p,full_m,full_z = (mask.sum(axis=0) for mask in (positive_orig,negative_orig,zero_orig))
                        pair = 2*full_p*full_m/len(ids_f)**2
                        existential = ((full_p>0)&(full_m>0)).astype(float)
                        zeros = full_z/len(ids_f)
                        unanimous_f = (predictions[family].sum(axis=0)==0)|(
                            predictions[family].sum(axis=0)==len(ids_f))
                        saved_f = row["reports"]["relative"][family]
                        assert_saved(pair[unanimous_f].mean(axis=1).mean(),saved_f["unanimous_pair"],
                                     f"seed={seed},{family},unanimous_pair")
                        assert_saved(existential[unanimous_f].mean(axis=1).mean(),
                                     saved_f["unanimous_existential"],f"seed={seed},{family},unanimous_existential")
                        unanimous_rows.append({"seed":seed,"family":family,"count":int(unanimous_f.sum()),
                            "fraction":float(unanimous_f.mean()),
                            "pair_features":pair[unanimous_f].mean(axis=0).tolist(),
                            "existential_features":existential[unanimous_f].mean(axis=0).tolist(),
                            "zero_features":zeros[unanimous_f].mean(axis=0).tolist()})
                    if example is None and seed == 31001:
                        i_ids=members["interaction"]
                        i_weights=vectors["interaction"][i_ids]
                        i_scales=a["interaction_scale"][i_ids]
                        safe=np.where(i_scales==0,1,i_scales)[:,None]
                        ig1=(x[:,0]-baseline[0])[None,:]*(i_weights[:,1,None]+i_weights[:,3,None]*(x[:,1]+baseline[1])[None,:]/2)
                        ig2=(x[:,1]-baseline[1])[None,:]*(i_weights[:,2,None]+i_weights[:,3,None]*(x[:,0]+baseline[0])[None,:]/2)
                        signs=np.stack((np.sign(np.where(np.abs(ig1/safe)>TAU,ig1/safe,0)),
                                        np.sign(np.where(np.abs(ig2/safe)>TAU,ig2/safe,0))),axis=2)
                        for point in np.flatnonzero(matched):
                            if example is not None: break
                            for feature in (0,1):
                                if example is not None: break
                                for left in range(len(i_ids)):
                                    if not keeps["interaction"][left,point] or signs[left,point,feature]==0: continue
                                    candidates=np.flatnonzero(keeps["interaction"][left+1:,point] &
                                                (signs[left+1:,point,feature]==-signs[left,point,feature]))
                                    if len(candidates):
                                        right=left+1+int(candidates[0]); pair_ids=[int(i_ids[left]),int(i_ids[right])]
                                        models=[]
                                        for idx in (left,right):
                                            vector=i_weights[idx]; raw=raw_ig(vector,"interaction",x[point:point+1],None,baseline,None)[0]
                                            score=float(scores(vector[None,:],"interaction",x[point:point+1],None)[0,0])
                                            baseline_score=float(scores(vector[None,:],"interaction",baseline[None,:],None)[0,0])
                                            models.append({"candidate_id":int(i_ids[idx]),"coefficients":vector.tolist(),
                                                "training_errors":int(a["interaction_errors"][i_ids[idx]]),
                                                "continuous_score":score,"prediction":bool(score>=0),
                                                "raw_ig":raw.tolist(),"score_sd":float(i_scales[idx]),
                                                "normalized_ig":(raw/i_scales[idx]).tolist(),
                                                "strict_sign":[int(v) for v in signs[idx,point]],
                                                "raw_completeness_residual":float(raw.sum()-(score-baseline_score)),
                                                "normalized_completeness_residual":float((raw/i_scales[idx]).sum()-(score-baseline_score)/i_scales[idx]),
                                                "main_effect_factor":float(vector[feature+1]),
                                                "interaction_factor":float(vector[3]*(x[point,1-feature]+baseline[1-feature])/2)})
                                        example={"seed":seed,"gamma":gamma,"evaluation_row":int(point),
                                                 "feature":feature+1,"x":x[point].tolist(),"baseline":baseline.tolist(),
                                                 "eligible_cap_errors":row["fits"]["interaction"]["cap_errors"],
                                                 "reference_label":bool(anchor[point]),"models":models}
                                        break
    if example is None:
        raise AssertionError("No deterministic eligible-model example found for seed 31001")
    # Export the exact eligible IDs, archived errors, and independently enumerated coefficients.
    selected = next(r for r in rows if r["seed"] == 31001 and r["gamma"] == 2)
    with (np.load(ROOT / "synthetic" / selected["arrays_path"], allow_pickle=False) as a,
          (OUT / "seed31001_gamma2_relative_eligible_coefficients.csv").open("w", newline="") as stream):
        writer=csv.writer(stream)
        writer.writerow(["family","candidate_id","beta0_integer","beta1_integer","beta2_integer",
                         "beta3_integer","training_errors","class_relative_cap_errors"])
        for family in FAMILIES:
            for candidate_id in a[f"{family}_eligible"]:
                coeff=vectors[family][candidate_id].tolist()
                writer.writerow([family,int(candidate_id),*coeff,*([""] if len(coeff)==3 else []),
                                 int(a[f"{family}_errors"][candidate_id]),
                                 selected["fits"][family]["cap_errors"]])
    with (OUT / "coefficient_sign_counts.csv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(coefficient_rows[0]))
        writer.writeheader();writer.writerows(coefficient_rows)
    for name, data in (("nuisance_attribution_replicates.jsonl",nuisance_rows),
                       ("unanimous_replicates.jsonl",unanimous_rows),
                       ("original_feature_sign_fractions.jsonl",original_sign_rows)):
        (OUT / name).write_text("".join(json.dumps(r)+"\n" for r in data))
    (OUT / "actual_eligible_model_example.json").write_text(json.dumps(example,indent=2)+"\n")
    # Paired gamma summaries and direct comparisons to the original full-precision report.
    by_seed={(r["seed"],r["gamma"]):r for r in rows}
    gamma_paired=[]
    nuisance_ambiguity=[]
    for seed in range(31001,31101):
        zero=by_seed[seed,0];two=by_seed[seed,2]
        value=(two["reports"]["relative"]["interaction"]["conditioned_matched_pair"]
               - zero["reports"]["relative"]["interaction"]["conditioned_matched_pair"])
        gamma_paired.append({"seed":seed,"gamma0":zero["reports"]["relative"]["interaction"]["conditioned_matched_pair"],
                             "gamma2":two["reports"]["relative"]["interaction"]["conditioned_matched_pair"],
                             "difference":value,"gamma0_coverage":zero["reports"]["relative"]["coverage_fraction"],
                             "gamma2_coverage":two["reports"]["relative"]["coverage_fraction"]})
        nuisance_ambiguity.append({"seed":seed,"linear":two["reports"]["relative"]["linear"]["predictive_ambiguity_full"],
          "nuisance":two["reports"]["relative"]["nuisance"]["predictive_ambiguity_full"]})
    with (OUT/"paired_gamma_differences.csv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(gamma_paired[0]));writer.writeheader();writer.writerows(gamma_paired)
    with (OUT/"nuisance_predictive_ambiguity_pairs.csv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(nuisance_ambiguity[0]));writer.writeheader();writer.writerows(nuisance_ambiguity)
    original_primary=json.loads((ROOT/"validation_summary.json").read_text())["primary"]
    for label in ("interaction_minus_linear","interaction_minus_nuisance"):
        values=[by_seed[seed,2]["contrasts"][label] for seed in range(31001,31101)]
        computed=paired(values)
        assert_saved(computed["mean"],original_primary[label]["difference_percentage_points"]["mean"]/100,label+" mean")
        for i in (0,1): assert_saved(computed["ci95"][i],original_primary[label]["ci95_percentage_points"][i]/100,label+" CI")
    coefficient_summary={}
    for gamma in (0,2):
        coefficient_summary[str(gamma)]={}
        for policy in ("relative","common","population","intersection"):
            coefficient_summary[str(gamma)][policy]={}
            for family in FAMILIES:
                coefficient_summary[str(gamma)][policy][family]={}
                for feature in (1,2):
                    subset=[r for r in coefficient_rows if r["gamma"]==gamma and r["policy"]==policy and
                            r["family"]==family and r["feature"]==feature]
                    coefficient_summary[str(gamma)][policy][family][str(feature)]={
                        "mean_positive_count":float(np.mean([r["positive"] for r in subset])),
                        "mean_negative_count":float(np.mean([r["negative"] for r in subset])),
                        "mean_zero_count":float(np.mean([r["zero"] for r in subset])),
                        "replicates_with_both_signs":sum(r["positive"]>0 and r["negative"]>0 for r in subset),
                        "replicates_with_conditioned_opposing_points":sum(r["conditioned_opposing_points_all"]>0 for r in subset),
                        "mean_conditioned_opposing_matched_points":float(np.mean([r["conditioned_opposing_points_matched"] for r in subset]))}
    nuisance_summary={}
    for gamma in (0,2):
        nuisance_summary[str(gamma)]={}
        for policy in ("relative","common","population","intersection"):
            subset=[r for r in nuisance_rows if r["gamma"]==gamma and r["policy"]==policy]
            nuisance_summary[str(gamma)][policy]={k:describe([r[k] for r in subset]) for k in
                ("eligible","matched_denominator","unanimous_denominator","full_pair","full_existential",
                 "full_zero","conditioned_matched_pair","conditioned_matched_existential","conditioned_matched_zero",
                 "unanimous_pair","unanimous_existential","unanimous_zero")}
    zero_summary={}
    for gamma in (0,2):
        zero_summary[str(gamma)]={}
        for policy in ("relative","common","population","intersection"):
            zero_summary[str(gamma)][policy]={}
            for family in FAMILIES:
                subset=[r for r in zero_audit if r["gamma"]==gamma and r["policy"]==policy and
                        r["family"]==family and r["metric"]=="pair"]
                zero_summary[str(gamma)][policy][family]={mode:{"exact_zero_records":sum(r["is_exact_zero"] for r in subset if r["mode"]==mode),
                                                            "nonzero_records":sum(r["value"] is not None and r["value"]!=0 for r in subset if r["mode"]==mode),
                                                            "undefined_records":sum(r["undefined"] for r in subset if r["mode"]==mode)}
                                                         for mode in ("unconditional_full","unconditional_matched","conditioned_matched")}
    original_sign_summary={}
    for gamma in (0,2):
        original_sign_summary[str(gamma)]={}
        for policy in ("relative","common","population","intersection"):
            original_sign_summary[str(gamma)][policy]={}
            for family in ("linear","nuisance"):
                original_sign_summary[str(gamma)][policy][family]={}
                for feature in (1,2):
                    original_sign_summary[str(gamma)][policy][family][str(feature)]={}
                    for sign in ("positive","negative","near_zero"):
                        subset=[r for r in original_sign_rows if r["gamma"]==gamma and r["policy"]==policy and
                                r["family"]==family and r["feature"]==feature and r["sign"]==sign]
                        original_sign_summary[str(gamma)][policy][family][str(feature)][sign]={
                            "full":describe([r["full_fraction"] for r in subset]),
                            "conditioned_matched":describe([r["conditioned_matched_fraction"] for r in subset])}
    unanimous_summary={f:{"coverage":describe([r["fraction"] for r in unanimous_rows if r["family"]==f]),
                           "count":describe([r["count"] for r in unanimous_rows if r["family"]==f]),
                           **{k:[describe([r[k][i] for r in unanimous_rows if r["family"]==f]) for i in (0,1)]
                              for k in ("pair_features","existential_features","zero_features")}}
                       for f in FAMILIES}
    credit_features={}
    for family in ("linear","interaction"):
        credit_features[family]={k:describe([r["reports"]["relative"][family][k] for r in credit]) for k in
                                ("conditioned_matched_pair","conditioned_matched_existential","unanimous_pair",
                                 "unanimous_existential","conditioned_matched_zero","coverage_fraction")}
        credit_features[family]["pair_features"]=[describe([r["reports"]["relative"][family]["conditioned_matched_pair_features"][i] for r in credit]) for i in (0,1)]
        credit_features[family]["zero_features"]=[describe([r["reports"]["relative"][family]["conditioned_matched_zero_features"][i] for r in credit]) for i in (0,1)]
        credit_features[family]["unanimous_count"]=describe([r["reports"]["relative"][family]["unanimous_count"] for r in credit])
        credit_features[family]["coefficient_sign_counts"]={}
        for feature in (1,2):
            counts=[]
            for row in credit:
                with np.load(ROOT/"credit"/row["arrays_path"],allow_pickle=False) as a:
                    coeff=vectors[family][a[f"{family}_eligible"],feature]
                    counts.append([int(np.sum(coeff>0)),int(np.sum(coeff<0)),int(np.sum(coeff==0))])
            credit_features[family]["coefficient_sign_counts"][str(feature)]={name:describe([c[i] for c in counts]) for i,name in enumerate(("positive","negative","zero"))}
    risk_value=manifest["conditions"]["2"]["linear"]["precision"]["risk_diff_p99"]
    summary={"configuration_sha256":hashlib.sha256(Path("multiplicity_pilot/phase3_config.json").read_bytes()).hexdigest(),
             "verification_script_sha256":hashlib.sha256(Path("multiplicity_pilot/phase3_stop4b_verify.py").read_bytes()).hexdigest(),
             "seed31001_example":example,"seed31001_coefficient_table":[r for r in coefficient_rows if r["seed"]==31001 and r["gamma"]==2 and r["policy"]=="relative"],
             "coefficient_signs":coefficient_summary,"zero_audit":zero_summary,
             "original_feature_signs":original_sign_summary,"nuisance_feature":nuisance_summary,
             "gamma_paired":paired([r["difference"] for r in gamma_paired]),
             "gamma_means":{str(g):describe([r["gamma"+str(g)] for r in gamma_paired]) for g in (0,2)},
             "gamma_coverage":{str(g):describe([r["gamma"+str(g)+"_coverage"] for r in gamma_paired]) for g in (0,2)},
             "nuisance_predictive_ambiguity":paired([r["nuisance"]-r["linear"] for r in nuisance_ambiguity]),
             "unanimous":unanimous_summary,"credit":credit_features,
             "risk_precision_margin":{"observed":risk_value,"threshold":.002,"absolute_margin":.002-risk_value,
                                      "relative_margin_fraction":(.002-risk_value)/.002}}
    (OUT/"diagnostic_summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps({"status":"VERIFIED","example_row":example["evaluation_row"],
      "nuisance_primary":nuisance_summary["2"]["relative"]["conditioned_matched_pair"]["mean"],
      "gamma_paired":summary["gamma_paired"],"nuisance_predictive_ambiguity":summary["nuisance_predictive_ambiguity"]}))


if __name__ == "__main__":
    run()
