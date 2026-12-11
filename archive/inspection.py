import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

df = pd.read_csv("raw_earthquake_data.csv")

df.head()

df.tail()

df.info()

for col in df.columns:
    print(f"Column {col}:")
    print(f"Number of unique values: {len(df[col].value_counts())}")
    print(f"Number of null values: {df[col].isnull().sum()}")
    print("------------------------------")

duplicates = df.duplicated().sum()
print(f"Number of duplicate rows: {duplicates}")
print(f"Number of duplicate ids: {df['id'].duplicated().sum()}")

numerical_features = df.select_dtypes(include=['int64', 'float64']).columns.tolist()

numerical_features

object_features = df.select_dtypes(include=['object']).columns.tolist()

object_features

df[numerical_features].describe()

missing_pct = (df.isnull().sum() / len(df) * 100).round(2).sort_values(ascending=False)
missing_pct[missing_pct > 0]

df[df['depth_km'] < 0]

print(f"Rows with negative magnitude: {(df['properties.mag'] < 0).sum()}")
df[df['properties.mag'] < 0].head()

df['properties.type'].value_counts()

df['properties.magType'].value_counts()

df['properties.status'].value_counts()

for col in numerical_features:
    q1 = df[col].quantile(0.25)
    q3 = df[col].quantile(0.75)
    iqr = q3 - q1
    outliers = df[(df[col] < q1 - 1.5 * iqr) | (df[col] > q3 + 1.5 * iqr)]
    print(f"{col}: {len(outliers)} outliers")


    