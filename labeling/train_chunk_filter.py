import argparse
import os
import pickle
import joblib
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score

from src.core.embedding.sentence_transformer_embedder import SentenceTransformerEmbedder
from src.config.config_schema import config


def train_gradient_boosting_filter():
    parser = argparse.ArgumentParser(description="Train GB for chunk filter")
    parser.add_argument(
        "--data-file",
        type=str,
        help="Input file with labeled data"
    )
    args = parser.parse_args()

    labeled_file = args.data_file
    if not os.path.exists(labeled_file):
        print(f"❌ Файл {labeled_file} не найден!")
        print("Сначала запустите: python scripts/manual_label_chunks.py")
        return

    with open(labeled_file, "rb") as f:
        labeled_data = pickle.load(f)

    print(f"📊 Загружено {len(labeled_data)} размеченных чанков")

    texts = [item[0] for item in labeled_data]
    labels = [item[1] for item in labeled_data]

    useful_count = sum(labels)
    garbage_count = len(labels) - useful_count
    print(f"   Полезные: {useful_count}")
    print(f"   Мусорные: {garbage_count}")

    print("\n🔄 Генерация эмбеддингов...")
    embedder = SentenceTransformerEmbedder(config)
    embeddings = embedder.encode(texts)
    print(f"   Эмбеддинги сгенерированы, форма: {len(embeddings[0])}")

    X_train, X_test, y_train, y_test = train_test_split(
        embeddings, labels,
        test_size=0.2,
        random_state=42,
        stratify=labels
    )

    print(f"\n📊 Разделение данных:")
    print(f"   Train: {len(X_train)} samples")
    print(f"   Test: {len(X_test)} samples")

    print("\n🏋️ Обучение Gradient Boosting...")

    gb_clf = GradientBoostingClassifier(
        n_estimators=100,
        learning_rate=0.1,
        max_depth=5,
        min_samples_split=20,
        min_samples_leaf=10,
        subsample=0.8,
        random_state=42
    )

    gb_clf.fit(X_train, y_train)

    y_pred = gb_clf.predict(X_test)
    y_proba = gb_clf.predict_proba(X_test)[:, 1]

    print("\n" + "=" * 60)
    print("ОЦЕНКА КЛАССИФИКАТОРА")
    print("=" * 60)
    print(classification_report(y_test, y_pred, target_names=["Мусор", "Полезный"]))

    print("\nМатрица ошибок:")
    print(confusion_matrix(y_test, y_pred))

    auc_score = roc_auc_score(y_test, y_proba)
    print(f"\nROC-AUC Score: {auc_score:.4f}")

    print("\n🔄 Cross-validation (5-fold):")
    cv_scores = cross_val_score(gb_clf, embeddings, labels, cv=5, scoring='accuracy')
    print(f"   Средняя accuracy: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")

    print("\n🔍 Поиск лучших гиперпараметров...")

    param_grid = {
        'n_estimators': [50, 100, 150],
        'learning_rate': [0.05, 0.1, 0.2],
        'max_depth': [3, 5, 7],
        'min_samples_split': [10, 20, 50]
    }

    grid_search = GridSearchCV(
        GradientBoostingClassifier(random_state=42),
        param_grid,
        cv=3,
        scoring='accuracy',
        n_jobs=-1,
        verbose=1
    )

    grid_search.fit(X_train, y_train)

    print(f"\n✅ Лучшие параметры: {grid_search.best_params_}")
    print(f"   Лучшая accuracy: {grid_search.best_score_:.4f}")

    best_clf = grid_search.best_estimator_

    y_pred_best = best_clf.predict(X_test)
    print("\n" + "=" * 60)
    print("ОЦЕНКА ЛУЧШЕЙ МОДЕЛИ")
    print("=" * 60)
    print(classification_report(y_test, y_pred_best, target_names=["Мусор", "Полезный"]))

    os.makedirs("models", exist_ok=True)

    joblib.dump(best_clf, "models/chunk_filter/chunk_filter_gb.pkl")
    print("\n✅ Лучшая модель сохранена в models/chunk_filter/chunk_filter_gb.pkl")

    errors = []
    for i, (true, pred, text) in enumerate(zip(y_test, y_pred_best, X_test)):
        if true != pred:
            original_text = texts[labels.index(true)]
            errors.append({
                "true": "полезный" if true == 1 else "мусор",
                "pred": "полезный" if pred == 1 else "мусор",
                "text": original_text[:200]
            })

    print(f"\n📊 Анализ ошибок (первые 5):")
    for i, err in enumerate(errors[:5]):
        print(f"\n{i + 1}. True: {err['true']} | Pred: {err['pred']}")
        print(f"   Текст: {err['text']}...")

    print("\n" + "=" * 60)
    print("✅ ОБУЧЕНИЕ ЗАВЕРШЕНО!")
    print("=" * 60)


train_gradient_boosting_filter()
