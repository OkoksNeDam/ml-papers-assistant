import argparse
import pickle
from pathlib import Path
from src.core.chunking.recursive_chunker import RecursiveChunker
from src.config.config_schema import config
from src.utils.pdf_extractor import PDFTextExtractor


def manual_labeling():
    parser = argparse.ArgumentParser(description="Manual label chunks")
    parser.add_argument(
        "--samples",
        type=int,
        default=5,
        help="Number of PDF files to take"
    )
    parser.add_argument(
        "--input-path",
        default="data",
        help="PDFs input folder"
    )

    args = parser.parse_args()

    chunker = RecursiveChunker(config)
    extractor = PDFTextExtractor()

    labeled_data = []

    pdf_files = list(Path(args.input_path).rglob("*.pdf"))[:args.samples]

    for pdf_file in pdf_files:
        print(f"\n{'=' * 60}")
        print(f"Файл: {pdf_file.name}")
        print('=' * 60)

        text = extractor.extract_text(str(pdf_file))
        if not text:
            continue

        from src.core.models.article import Article
        article = Article.create(title=pdf_file.stem, text=text)
        chunks = chunker.chunk_article(article)

        for i, chunk in enumerate(chunks):
            print(f"\n--- Чанк {i + 1}/{len(chunks)} ---")
            print(chunk.text[:300])
            print("-" * 40)

            label = input("Полезный? (y/n/skip): ").lower()

            if label == 'y':
                labeled_data.append((chunk.text, 1))
                print("✅ Отмечен как полезный")
            elif label == 'n':
                labeled_data.append((chunk.text, 0))
                print("❌ Отмечен как мусорный")
            elif label == 'skip':
                print("⏭️ Пропущен")
            else:
                print("❓ Непонятно, пропускаем")

        with open("labeling/labeled_chunks.pkl", "wb") as f:
            pickle.dump(labeled_data, f)
        print(f"\n💾 Сохранено {len(labeled_data)} размеченных чанков")

    print(f"\n✅ Готово! Всего размечено: {len(labeled_data)} чанков")


manual_labeling()
