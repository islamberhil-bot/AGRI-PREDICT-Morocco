from pathlib import Path
import pandas as pd
import numpy as np
import joblib
import shap
import matplotlib.pyplot as plt

from lime.lime_tabular import LimeTabularExplainer

OUTPUT = Path("reports/xai")
OUTPUT.mkdir(parents=True, exist_ok=True)

bundle = joblib.load("models/automl/flaml_best.joblib")

automl = bundle["model"]
model = automl.model.estimator
preprocessor = bundle["preprocessor"]
features = bundle["features"]

train = pd.read_csv("data/processed/ml/train.csv")
val = pd.read_csv("data/processed/ml/validation.csv")

X_train = preprocessor.transform(train[features])
X_val = preprocessor.transform(val[features])

names = preprocessor.get_feature_names_out()

print("GENERATING SHAP EXPLANATIONS")

explainer = shap.TreeExplainer(model)
values = explainer(X_val)

values.feature_names = list(names)

# 1. Global feature importance

shap.plots.bar(
    values,
    max_display=15,
    show=False
)

plt.tight_layout()
plt.savefig(
    OUTPUT / "01_shap_importance.png",
    dpi=180,
    bbox_inches="tight"
)
plt.close()

# 2. SHAP Beeswarm

shap.plots.beeswarm(
    values,
    max_display=15,
    show=False
)

plt.tight_layout()
plt.savefig(
    OUTPUT / "02_shap_beeswarm.png",
    dpi=180,
    bbox_inches="tight"
)
plt.close()

# 3. Individual prediction

candidates = val.index[
    val.crop == "soft_wheat"
]

idx = int(candidates[0])

shap.plots.waterfall(
    values[idx],
    max_display=12,
    show=False
)

plt.savefig(
    OUTPUT / "03_shap_waterfall.png",
    dpi=180,
    bbox_inches="tight"
)
plt.close()

# 4. LIME on original agricultural features

print("GENERATING LIME EXPLANATION")

categorical = ["region", "location_key", "crop"]

train_lime = train[features].copy()
val_lime = val[features].copy()

categorical_names = {}
categorical_indices = []
mappings = {}

for col in categorical:

    categories = sorted(train[col].unique())

    categories += sorted(
        set(val[col]) - set(categories)
    )

    mapping = {
        value: i
        for i, value in enumerate(categories)
    }

    mappings[col] = categories

    train_lime[col] = train_lime[col].map(mapping)
    val_lime[col] = val_lime[col].map(mapping)

    index = features.index(col)

    categorical_indices.append(index)
    categorical_names[index] = categories

def predict_raw(data):

    frame = pd.DataFrame(data, columns=features)

    for col in categorical:

        categories = mappings[col]

        indices = np.clip(
            np.rint(frame[col]).astype(int),
            0,
            len(categories)-1
        )

        frame[col] = [
            categories[i] for i in indices
        ]

    encoded = preprocessor.transform(frame)

    return np.maximum(automl.predict(encoded), 0)

lime_explainer = LimeTabularExplainer(
    training_data=train_lime.to_numpy(dtype=float),
    feature_names=features,
    categorical_features=categorical_indices,
    categorical_names=categorical_names,
    mode="regression",
    random_state=42
)

explanation = lime_explainer.explain_instance(
    val_lime.iloc[idx].to_numpy(dtype=float),
    predict_raw,
    num_features=10,
    num_samples=3000
)

explanation.save_to_file(
    str(OUTPUT / "04_lime_explanation.html")
)

fig = explanation.as_pyplot_figure()

fig.tight_layout()
fig.savefig(
    OUTPUT / "05_lime_explanation.png",
    dpi=180,
    bbox_inches="tight"
)
plt.close(fig)

print("\nSELECTED OBSERVATION:")

print(val.iloc[idx][[
    "year",
    "region",
    "location_key",
    "crop",
    "yield_t_ha"
]])

print("\nPREDICTED YIELD:",
      predict_raw(
          val_lime.iloc[[idx]].to_numpy(dtype=float)
      )[0])

print("\nLIME LOCAL FIDELITY:", explanation.score)

print("\nLIME EXPLANATION:")
for feature, weight in explanation.as_list():
    print(feature, ":", round(weight, 5))

print("\nXAI COMPLETED SUCCESSFULLY")
