"""Teaching reference for Tutorial 4, not the original notebook's answers.
Run from learning_notes: python tutorial_reference.py
Optional: --data PATH_TO_DAY_CSV --output OUTPUT_DIRECTORY
Requirements: numpy, scipy, scikit-learn, matplotlib.
Initial model selection uses only 2011. Adaptation uses Jan-Mar 2012;
Apr-Dec 2012 is the common final evaluation interval for adaptation.
"""
from pathlib import Path
import argparse
import csv
import json
import warnings
import numpy as np
from sklearn.base import clone
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression, Ridge, Lasso, OrthogonalMatchingPursuit
from sklearn.kernel_ridge import KernelRidge
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.metrics import mean_squared_error, mean_absolute_error
import sklearn

p = argparse.ArgumentParser()
p.add_argument('--data', type=Path, default=Path(__file__).resolve().parent.parent / 'tut4/Bike-Sharing-Dataset/day.csv')
p.add_argument('--output', type=Path, default=Path(__file__).resolve().parent / 'assets')
a = p.parse_args()
a.output.mkdir(parents=True, exist_ok=True)
with a.data.open() as f:
    records = sorted(csv.DictReader(f), key=lambda row: row["dteday"])
# Preserve the notebook's numeric columns and dummy-column order.
# Categories below are learned from the training year only.
numeric = ['yr', 'holiday', 'workingday', 'temp', 'atemp', 'hum', 'windspeed']
categorical = ['season', 'mnth', 'weekday', 'weathersit']
year = np.array([int(r['yr']) for r in records])
month = np.array([int(r['mnth']) for r in records])
y = np.array([float(r['cnt']) for r in records])
train_mask = year == 0
test_mask = year == 1
features = list(numeric)
columns = [np.array([float(r[c]) for r in records]) for c in numeric]
for c in categorical:
    levels = sorted({int(r[c]) for r in records if r['yr'] == '0'})
    for level in levels:
        features.append(f'{c}_{level}')
        columns.append(np.array([int(r[c]) == level for r in records], dtype=float))
X = np.column_stack(columns)
Xtr, ytr = X[train_mask], y[train_mask]
Xte, yte = X[test_mask], y[test_mask]
cv = TimeSeriesSplit(n_splits=5)

def evaluate(model, xx, yy):
    pred = model.predict(xx)
    return {'RMSE': float(np.sqrt(mean_squared_error(yy, pred))),
            'MAE': float(mean_absolute_error(yy, pred)),
            'mean_prediction_error': float(np.mean(pred - yy))}

def search(estimator, grid):
    fitted = GridSearchCV(estimator, grid, scoring='neg_mean_squared_error', cv=cv)
    fitted.fit(Xtr, ytr)
    return fitted

models = {
    'dummy_mean': DummyRegressor(strategy='mean').fit(Xtr,ytr),
    'dummy_median': DummyRegressor(strategy='median').fit(Xtr,ytr),
    'OLS': LinearRegression().fit(Xtr,ytr),
}
ridge_search = search(Ridge(), {'alpha': [0.01,0.1,1,10,100,1000,10000]})
models['Ridge'] = ridge_search.best_estimator_
lasso_search = search(Lasso(max_iter=50000), {'alpha': [0.1,1,10,100,1000]})
models['LASSO'] = lasso_search.best_estimator_
models['OMP_10'] = OrthogonalMatchingPursuit(n_nonzero_coefs=10).fit(Xtr,ytr)
# A single nonlinear candidate family, with a small prespecified grid.
krr_search = search(KernelRidge(kernel='rbf'), {'alpha': [0.01,0.1,1,10], 'gamma': [0.01,0.1,1]})
models['RBF_KernelRidge'] = krr_search.best_estimator_

result = {
    'versions': {'numpy': np.__version__, 'sklearn': sklearn.__version__},
    'feature_names': features,
    'shapes': {'train': list(Xtr.shape), 'test': list(Xte.shape)},
    'cv': [{'train_n': len(t), 'validation_n': len(v), 'train_last_index': int(t[-1]), 'validation_first_index': int(v[0])} for t,v in cv.split(Xtr)],
    'parameters': {'Ridge': ridge_search.best_params_, 'LASSO': lasso_search.best_params_, 'RBF_KernelRidge': krr_search.best_params_},
    'scores': {name:{'train':evaluate(m,Xtr,ytr), 'test':evaluate(m,Xte,yte)} for name,m in models.items()},
    'LASSO_intercept': float(models['LASSO'].intercept_),
    'LASSO_coefficients': [{'feature':features[i], 'coefficient':float(models['LASSO'].coef_[i])} for i in np.argsort(abs(models['LASSO'].coef_))[::-1]],
    'OMP_selected': [{'feature':features[i], 'coefficient':float(models['OMP_10'].coef_[i])} for i in range(len(features)) if models['OMP_10'].coef_[i] != 0],
}

# Adaptation: choose Ridge in advance to keep all four strategies comparable.
# Fix alpha using the training-year search; do not select it on Apr-Dec 2012.
new_mask = test_mask & (month <= 3)
future_mask = test_mask & (month >= 4)
Xnew, ynew = X[new_mask], y[new_mask]
Xfuture, yfuture = X[future_mask], y[future_mask]
old = models['Ridge']
new_only = clone(old).fit(Xnew,ynew)
combined = clone(old).fit(np.vstack([Xtr,Xnew]), np.concatenate([ytr,ynew]))
residual = ynew - old.predict(Xnew)
correction = clone(old).fit(Xnew,residual)
class AdditiveCorrection:
    def predict(self, xx):
        return old.predict(xx) + correction.predict(xx)
adapted = {'old_model':old, 'new_only':new_only, 'combined':combined, 'residual_correction':AdditiveCorrection()}
result['adaptation'] = {
    'new_train_n':len(ynew), 'future_test_n':len(yfuture), 'combined_train_n':len(ytr)+len(ynew),
    'scores': {name:evaluate(m,Xfuture,yfuture) for name,m in adapted.items()},
}
(a.output/'tutorial_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(json.dumps({'parameters':result['parameters'], 'scores':result['scores'], 'adaptation':result['adaptation'], 'LASSO_top8':result['LASSO_coefficients'][:8]},ensure_ascii=False,indent=2))

# Figures are derived from the supplied data and this teaching reference run.
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from datetime import date
plt.rcParams.update({'svg.fonttype':'none','font.family':['Arial Unicode MS','DejaVu Sans'],'font.size':11})
assets = a.output
assets.mkdir(exist_ok=True)
dates = [date.fromisoformat(r['dteday']) for r in records]
fig,ax=plt.subplots(figsize=(10,3.6),layout='constrained')
ax.plot(dates,y,color='#436787',linewidth=1,label='Daily rentals（每日租借次数）')
ax.axvline(date(2012,1,1),color='#db5c4a',linewidth=1.5,linestyle='--',label='2012 boundary（跨年分界）')
ax.axvspan(date(2012,1,1),date(2012,3,31),color='#efc86b',alpha=.3,label='Adaptation data（适应训练期）')
ax.set(ylabel='Count（次数/天）',xlabel='Date（日期）')
ax.legend(loc='upper left',fontsize=9,ncol=1)
ax.grid(alpha=.2)
fig.savefig(assets/'tutorial_count_over_time.svg')
plt.close(fig)
fig,axes=plt.subplots(1,2,figsize=(10,4.2),layout='constrained')
for ax,key,title in zip(axes,['old_model','combined'],['Old Ridge（原岭回归）','Combined Ridge（合并数据岭回归）']):
    pred=adapted[key].predict(Xfuture)
    ax.scatter(yfuture,pred,s=11,alpha=.65,color='#436787')
    ax.plot([0,9000],[0,9000],color='#db5c4a',linewidth=1)
    score=result['adaptation']['scores'][key]
    ax.set(xlim=(0,9000),ylim=(0,9000),xlabel='True count（真实次数）',ylabel='Prediction（预测次数）',title=f"{title}\nRMSE={score['RMSE']:.1f}, MAE={score['MAE']:.1f}")
    ax.set_aspect('equal');ax.grid(alpha=.2)
fig.savefig(assets/'tutorial_ridge_adaptation.svg')
plt.close(fig)
