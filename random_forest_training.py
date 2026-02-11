import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.datasets import make_classification
import joblib

# generate sample dataset
# you can replace this with your own data
X, y = make_classification(
    n_samples=1000,
    n_features=20,
    n_informative=15,
    n_redundant=5,
    random_state=42
)

# split data into train and test sets
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# initialize random forest classifier
rf_model = RandomForestClassifier(
    n_estimators=100,
    max_depth=10,
    random_state=42,
    n_jobs=-1
)

# train the model
print("training random forest model...")
rf_model.fit(X_train, y_train)

# make predictions
y_pred = rf_model.predict(X_test)

# evaluate the model
accuracy = accuracy_score(y_test, y_pred)
print(f"\naccuracy: {accuracy:.4f}")
print("\nclassification report:")
print(classification_report(y_test, y_pred))
print("\nconfusion matrix:")
print(confusion_matrix(y_test, y_pred))

# feature importance
feature_importance = pd.DataFrame({
    'feature': [f'feature_{i}' for i in range(X.shape[1])],
    'importance': rf_model.feature_importances_
}).sort_values('importance', ascending=False)

print("\ntop 10 important features:")
print(feature_importance.head(10))

# save the trained model
model_filename = 'random_forest_model.pkl'
joblib.dump(rf_model, model_filename)
print(f"\nmodel saved as {model_filename}")
