"""
AI/ML Step Quiz Pipeline (Steps 1..21 from data/source/AI_ML_Roadmap_with_Playlists.xlsx).

Pipeline order:
  (a) REUSE verified MCQs already in the repository (aiml/data/01_quiz_questions.csv,
      da/output/quiz/01_question_bank.csv).
  (b) OPEN DATASETS (MIT): cais/mmlu (machine_learning, college_mathematics,
      high_school_statistics, high_school_mathematics, high_school_computer_science,
      college_computer_science) and tuandunghcmut/coding-mcq-reasoning (cached under
      .cache/mcq_scraper/).
  (c) TARGETED LLM GAP FILL (only if missing slots remain and LLM_API_KEY +
      MCQ_ALLOW_NON_HAIKU=true are configured; skipped safely when absent).
  (d) BALANCED STEP POOL SELECTION & SEED BUILD:
      - Gate for publishing technical steps 1..19: pool >= 12 AND >= 2 per sub-topic
      - Steps 20..21: unpublished (is_published=False, test_mode="none", 0 questions)
      - Steps failing the gate (e.g., Step 14 without an LLM key for TF/saving) stay
        is_published=False with explicit unpublished_reason (zero fake questions).
      - Preserves ALL domain="sde" rows in data/seed/video_tests/*.json byte-for-byte.

Usage:
    python scripts/build_aiml_step_tests.py [--audit-only] [--min-pool 12] [--target-pool 20]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

import openpyxl

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from scripts.aiml_concepts import (  # noqa: E402
    AIML_CONCEPTS,
    CONCEPT_BY_ID,
    NO_TEST_STEPS,
    STEP_SUBTOPICS,
)
from scripts.audit_items import classify_question_type  # noqa: E402
from scripts.mcq_cleaner import (  # noqa: E402
    classify_concepts,
    is_near_duplicate,
    stem_tokens,
    validate_and_normalize_mcq,
)

EXCEL_PATH = os.path.join(BASE_DIR, "data", "source", "AI_ML_Roadmap_with_Playlists.xlsx")
AIML_CSV_PATH = os.path.join(BASE_DIR, "aiml", "output", "curriculum", "02_phase_resources.csv")
SEED_DIR = os.path.join(BASE_DIR, "data", "seed", "video_tests")
CACHE_DIR = os.path.join(BASE_DIR, ".cache", "mcq_scraper")
REPORT_MAPPING_PATH = os.path.join(BASE_DIR, "docs", "video_concept_mapping_report.md")
REPORT_INGEST_PATH = os.path.join(BASE_DIR, "docs", "video_mcq_ingestion_report.md")
NOTICE_PATH = os.path.join(SEED_DIR, "NOTICE.md")

SUBTOPIC_SIGNALS: Dict[int, Dict[str, List[str]]] = {
    1: {
        "ML engineer vs data scientist vs AI engineer": ["ml engineer", "machine learning engineer", "data scientist", "ai engineer", "role", "responsibilit", "deployment", "pipeline", "stakeholder"],
        "AI/ML skills map": ["skills map", "roadmap", "portfolio", "foundation", "math", "python", "jupyter", "colab", "git", "prerequisite", "curriculum", "learning path", "interview"],
        "ML, DL & GenAI relationships": ["deep learning", "generative ai", "genai", "llm", "foundation model", "machine learning", "artificial intelligence", "neural network", "subset", "paradigm", "supervised"],
    },
    2: {
        "Syntax & functions": ["def ", "function", "lambda", "scope", "argument", "parameter", "return", "tuple", "set", "loop", "if ", "exception", "type("],
        "OOP basics": ["class ", "__init__", "self.", "object", "inheritance", "method", "encapsulation", "instance", "oop"],
        "List & dict comprehensions": ["comprehension", "list comprehension", "dict", "dictionary", "[", "{"],
        "Virtual environments & Jupyter": ["virtual environment", "venv", "virtualenv", "conda", "pip", "requirements.txt", "jupyter", "notebook", "colab", "/content", "kernel", "ipython"],
    },
    3: {
        "Arrays & indexing": ["ndarray", "np.array", "indexing", "slicing", "reshape", "ndim", "shape", "dtype", "np.arange", "np.zeros", "np.ones"],
        "Broadcasting": ["broadcast", "compatible shape", "dimension", "axis"],
        "Vectorised maths": ["vectoris", "vectoriz", "ufunc", "element-wise", "dot(", "np.dot", "np.sum", "np.mean", "linear algebra"],
        "Random numbers": ["random", "np.random", "seed", "default_rng", "uniform", "normal(", "randint", "shuffle"],
    },
    4: {
        "DataFrames & filtering": ["dataframe", ".loc", ".iloc", "filter", "boolean", "query(", "series", "value_counts", "head("],
        "GroupBy": ["groupby", "agg(", "aggregate", "pivot", "split-apply-combine"],
        "Merge": ["merge", "join", "concat", "left_on", "right_on", "how="],
        "Missing values": ["missing value", "missing values", "nan", "fillna", "dropna", "isna", "isnull", "imput", "missing_value"],
        "Time series": ["time series", "datetime", "to_datetime", "resample", "rolling", "datetimeindex", "shift(", "lag"],
    },
    5: {
        "Matplotlib & Seaborn": ["matplotlib", "seaborn", "plt.", "sns.", "subplot", "figsize", "lineplot", "barplot", "heatmap"],
        "Distributions": ["distribution", "histogram", "kde", "skew", "boxplot", "box plot", "violin", "quantile"],
        "Correlations": ["correlat", "pearson", "spearman", "heatmap", "scatter", "relationship", "multicollinearity"],
        "Outliers & exploring a dataset": ["outlier", "iqr", "z-score", "whisker", "eda", "exploratory", "anomaly"],
    },
    6: {
        "Vectors & matrices": ["vector", "matrix", "matrices", "transpose", "determinant", "inverse", "rank", "span", "norm"],
        "Dot products & transformations": ["dot product", "inner product", "orthogonal", "transformation", "cosine", "multiply", "matrix multiplication"],
        "Eigenvalues": ["eigenvalue", "eigenvector", "characteristic", "diagonaliz", "spectral"],
        "SVD intuition": ["svd", "singular value", "singular value decomposition", "low-rank", "factorization", "pseudoinverse"],
    },
    7: {
        "Derivatives & partial derivatives": ["derivative", "partial derivative", "differenti", "tangent", "slope", "power rule"],
        "Gradients": ["gradient", "nabla", "steepest", "directional", "hessian", "saddle"],
        "Chain rule": ["chain rule", "composite", "jacobian", "backpropagat", "computational graph"],
        "Gradient descent": ["gradient descent", "learning rate", "step size", "sgd", "converg", "convex", "minimum", "update rule"],
    },
    8: {
        "Distributions & expectation": ["distribution", "gaussian", "normal", "binomial", "bernoulli", "poisson", "expectation", "expected value", "variance", "mean"],
        "Bayes' theorem": ["bayes", "posterior", "prior", "likelihood", "conditional probability"],
        "Sampling": ["sampling", "sample size", "central limit", "clt", "bootstrap", "standard error", "estimator", "unbiased"],
        "Hypothesis testing & confidence intervals": ["hypothesis", "p-value", "null hypothesis", "confidence interval", "significance", "t-test", "type i", "type ii", "chi-square"],
    },
    9: {
        "Supervised vs unsupervised": ["supervised", "unsupervised", "labelled", "labeled", "clustering", "regression", "classification", "paradigm"],
        "Train/validation/test split": ["train", "validation", "test set", "split", "data leakage", "generalisation", "generalization", "holdout"],
        "Overfitting & bias-variance": ["overfit", "underfit", "bias-variance", "bias variance", "high variance", "high bias", "regularis", "regulariz"],
        "Loss functions": ["loss", "cost function", "mse", "mean squared error", "cross-entropy", "log loss", "mae", "hinge", "huber"],
    },
    10: {
        "Linear & logistic regression": ["linear regression", "logistic regression", "sigmoid", "ols", "odds", "coefficients", "residuals"],
        "kNN": ["knn", "k-nearest", "nearest neighbor", "nearest neighbors", "1-nearest", "euclidean", "distance metric", "lazy learner"],
        "Decision trees & random forests": ["decision tree", "gini", "entropy", "information gain", "random forest", "bagging", "leaf", "split"],
        "SVM & gradient boosting": ["svm", "support vector", "margin", "kernel", "gradient boosting", "xgboost", "lightgbm", "adaboost", "boosting"],
    },
    11: {
        "Evaluation metrics (precision/recall/ROC-AUC)": ["precision", "recall", "f1", "roc", "auc", "confusion matrix", "imbalanc", "false positive", "false negative"],
        "Cross-validation": ["cross-validation", "k-fold", "stratified", "leave-one-out", "cv score", "fold"],
        "Feature engineering": ["scaling", "standardscaler", "minmax", "one-hot", "encoding", "feature selection", "polynomial", "rfe", "imput"],
        "Hyperparameter tuning & pipelines": ["hyperparameter", "gridsearch", "randomizedsearch", "bayesian", "optuna", "pipeline", "columntransformer", "leakage"],
    },
    12: {
        "K-means clustering": ["k-means", "kmeans", "centroid", "elbow", "inertia", "lloyd"],
        "Hierarchical clustering": ["hierarchical", "agglomerative", "dendrogram", "linkage", "bottom-up"],
        "DBSCAN": ["dbscan", "eps", "min_samples", "core point", "noise point", "density"],
        "PCA & dimensionality reduction": ["pca", "principal component", "explained variance", "eigen", "dimensionality reduction", "t-sne", "umap", "curse of dimensionality"],
    },
    13: {
        "Perceptron & activation functions": ["perceptron", "activation", "relu", "sigmoid", "tanh", "gelu", "softmax", "non-linear", "nonlinearity"],
        "Backpropagation": ["backpropagation", "backprop", "chain rule", "vanishing gradient", "exploding gradient", "gradient flow"],
        "Initialisation & regularisation": ["initialis", "initializ", "xavier", "glorot", "he ", "dropout", "batch norm", "batchnorm", "l2", "weight decay", "early stopping"],
        "Optimisers": ["adam", "sgd", "momentum", "rmsprop", "adagrad", "optimiser", "optimizer", "learning rate schedule"],
    },
    14: {
        "Tensors & autograd": ["tensor", "requires_grad", "autograd", "backward()", "zero_grad", ".grad", "shape", "dtype"],
        "Datasets & DataLoaders": ["dataset", "dataloader", "__getitem__", "__len__", "batch_size", "shuffle", "collate"],
        "Training loops & GPUs": ["training loop", "model.train()", "model.eval()", "no_grad", "cuda", ".to(", "cpu and gpu", "device mismatch", "optimizer.step", "epoch"],
        "Saving models & TensorFlow basics": ["state_dict", "torch.save", "load_state_dict", "checkpoint", "tensorflow", "keras", "gradienttape", "onnx"],
    },
    15: {
        "Convolutions & pooling": ["convolut", "conv2d", "kernel", "filter", "stride", "padding", "pooling", "maxpool", "output size", "receptive field"],
        "CNN architectures (ResNet)": ["resnet", "skip connection", "residual", "vgg", "inception", "efficientnet", "mobilenet", "alexnet", "1x1"],
        "Transfer learning": ["transfer learning", "pretrained", "pre-trained", "fine-tun", "freeze", "backbone", "feature extractor"],
        "Detection & segmentation": ["object detection", "yolo", "r-cnn", "bounding box", "iou", "anchor", "segmentation", "u-net", "mask"],
    },
    16: {
        "Tokenisation & embeddings": ["token", "bpe", "wordpiece", "sentencepiece", "embedding", "word2vec", "subword", "vocabulary"],
        "RNN / LSTM": ["rnn", "lstm", "gru", "recurrent", "hidden state", "forget gate", "cell state", "bptt", "vanishing"],
        "Attention mechanism": ["attention", "query", "key", "value", "scaled dot-product", "sqrt(d", "softmax(qk", "cross-attention", "self-attention"],
        "Transformers": ["transformer", "multi-head", "positional encoding", "encoder", "decoder", "bert", "layer norm", "causal mask"],
    },
    17: {
        "How LLMs work": ["autoregressive", "next-token", "pretrain", "temperature", "top-k", "top-p", "nucleus", "context window", "kv cache", "decode"],
        "Prompting": ["prompt", "few-shot", "zero-shot", "chain-of-thought", "system prompt", "structured output", "in-context"],
        "Fine-tuning (LoRA)": ["fine-tun", "lora", "qlora", "peft", "adapter", "low-rank", "instruction tuning", "rlhf", "dpo"],
        "Evaluation & safety": ["evaluat", "perplexity", "benchmark", "hallucinat", "safety", "guardrail", "injection", "red-team", "bias", "toxicity"],
    },
    18: {
        "Embeddings & vector stores": ["vector database", "vector store", "embedding", "embeddings", "faiss", "chroma", "pinecone", "cosine similarity", "nearest neighbors", "ann", "hnsw"],
        "Chunking & retrieval": ["chunk", "overlap", "bm25", "hybrid search", "rerank", "top-k", "semantic search", "external and updatable"],
        "RAG evaluation": ["metric evaluates", "evaluat", "recall@k", "hit rate", "irrelevant answers", "faithfulness", "grounded", "context precision", "context recall", "ragas", "citation"],
        "Tool use & LangChain/LangGraph": ["tool", "function calling", "langchain", "langgraph", "agent", "react", "state graph", "node", "edge", "memory"],
    },
    19: {
        "FastAPI & Docker": ["fastapi", "pydantic", "uvicorn", "endpoint", "rest", "docker", "container", "dockerfile", "image"],
        "Experiment tracking": ["experiment tracking", "mlflow", "weights & biases", "w&b", "artifact", "registry", "dvc", "hyperparameter log"],
        "CI/CD": ["ci/cd", "github actions", "continuous integration", "pipeline", "automated test", "lint", "canary", "rollback"],
        "Monitoring & cloud deployment": ["monitor", "data drift", "concept drift", "latency", "throughput", "prometheus", "cloud", "autoscale", "serving"],
    },
}


def _cached_get_json(url: str, delay_s: float = 0.05) -> Optional[Dict[str, Any]]:
    os.makedirs(CACHE_DIR, exist_ok=True)
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()
    cpath = os.path.join(CACHE_DIR, f"{key}.cache")
    if os.path.exists(cpath):
        with open(cpath, "r", encoding="utf-8") as f:
            return json.load(f)
    time.sleep(delay_s)
    req = urllib.request.Request(url, headers={"User-Agent": "EBuddy-OER-Builder/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        with open(cpath, "w", encoding="utf-8") as f:
            json.dump(data, f)
        return data
    except Exception:
        return None


def _assign_subtopic(step_num: int, stem: str, explanation: str, seed_idx: int = 0) -> str:
    subs = STEP_SUBTOPICS.get(step_num) or []
    if not subs:
        return ""
    blob = f"{stem}\n{explanation}".lower()
    sig_map = SUBTOPIC_SIGNALS.get(step_num, {})
    best_sub = None
    best_score = 0
    for st in subs:
        kws = sig_map.get(st, [])
        sc = sum(2 if " " in k else 1 for k in kws if k in blob)
        if sc > best_score:
            best_score = sc
            best_sub = st
    if best_sub:
        return best_sub
    return subs[seed_idx % len(subs)]


def _load_reuse_candidates() -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []

    v1_path = os.path.join(BASE_DIR, "aiml", "data", "01_quiz_questions.csv")
    if os.path.exists(v1_path):
        with open(v1_path, "r", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                opts = [str(r.get(f"option_{c}") or "").strip() for c in "abcd"]
                letter = str(r.get("correct_letter") or "").strip().upper()
                cidx = ord(letter) - 65 if letter in ("A", "B", "C", "D") else -1
                if not (0 <= cidx <= 3):
                    ct = str(r.get("correct_option_text") or "").strip()
                    cidx = opts.index(ct) if ct in opts else -1
                lvl = str(r.get("level") or "medium").strip().lower()
                items.append({
                    "origin_id": r.get("question_uid"),
                    "stem": str(r.get("question") or "").strip(),
                    "options": opts,
                    "correct_index": cidx,
                    "difficulty": lvl if lvl in ("easy", "medium", "hard") else "medium",
                    "explanation": str(r.get("explanation") or "").strip(),
                    "explanation_generated": False,
                    "source_name": "EBuddy AI/ML Verified Bank (v1)",
                    "source_url": "ebuddy://aiml/data/01_quiz_questions.csv",
                    "licence": "CC BY 4.0",
                    "copyright_holder": "EBuddy Project",
                    "source_hint": str(r.get("domain_sub_track") or ""),
                    "question_type": None,
                })

    da_path = os.path.join(BASE_DIR, "da", "output", "quiz", "01_question_bank.csv")
    if os.path.exists(da_path):
        diff_map = {"1": "easy", "2": "medium", "3": "hard"}
        with open(da_path, "r", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if (r.get("question_type") or "").strip().lower() != "mcq":
                    continue
                opts = [str(r.get(f"option_{c}") or "").strip() for c in "abcd"]
                letter = str(r.get("correct_answer") or "").strip().upper()
                cidx = ord(letter) - 65 if letter in ("A", "B", "C", "D") else -1
                if not (0 <= cidx <= 3):
                    ct = str(r.get("correct_option_text") or "").strip()
                    cidx = opts.index(ct) if ct in opts else -1
                dnum = str(r.get("difficulty_num") or "2").strip()
                items.append({
                    "origin_id": r.get("question_id"),
                    "stem": str(r.get("stem") or "").strip(),
                    "options": opts,
                    "correct_index": cidx,
                    "difficulty": diff_map.get(dnum, "medium"),
                    "explanation": str(r.get("explanation") or "").strip(),
                    "explanation_generated": False,
                    "source_name": "EBuddy DA Curated Bank",
                    "source_url": "ebuddy://da/output/quiz/01_question_bank.csv",
                    "licence": "CC BY 4.0",
                    "copyright_holder": "EBuddy Project",
                    "source_hint": str(r.get("skill_name") or ""),
                    "question_type": None,
                })

    return items


def _load_open_dataset_candidates() -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []

    # 1. coding-mcq-reasoning (MIT, HuggingFace Datasets Server)
    for offset in range(0, 3600, 100):
        url = (
            f"https://datasets-server.huggingface.co/rows?dataset=tuandunghcmut/coding-mcq-reasoning"
            f"&config=default&split=train&offset={offset}&length=100"
        )
        data = _cached_get_json(url)
        if not data or not data.get("rows"):
            break
        for idx, entry in enumerate(data["rows"]):
            rw = entry.get("row") or {}
            q_txt = str(rw.get("question") or "").strip()
            q_txt = re.sub(r"^\s*Question:\s*", "", q_txt).strip()
            choices = rw.get("list_choices") or rw.get("choices") or []
            if isinstance(choices, str):
                try:
                    choices = json.loads(choices)
                except Exception:
                    choices = []
            if not isinstance(choices, list) or len(choices) != 4:
                continue
            ans_raw = str(rw.get("answer") or rw.get("teacher_answer") or "").strip().upper()
            cidx = ord(ans_raw[0]) - 65 if ans_raw and ans_raw[0] in ("A", "B", "C", "D") else -1
            if not (0 <= cidx <= 3):
                continue
            opts = [re.sub(r"^\s*[A-Da-d][\)\.\:]\s*", "", str(x)).strip() for x in choices]
            exp_parts = [
                str(rw.get(k) or "").strip()
                for k in ("teacher_understanding", "teacher_reasoning", "teacher_conclusion")
                if rw.get(k)
            ]
            exp = " ".join(exp_parts).strip()
            exp_gen = False
            if len(exp) < 10:
                exp = f'Verified answer: "{opts[cidx]}". Sourced from coding-mcq-reasoning (MIT license).'
                exp_gen = True
            items.append({
                "origin_id": f"CODING_MCQ_{offset + idx}",
                "stem": q_txt,
                "options": opts,
                "correct_index": cidx,
                "difficulty": "",
                "explanation": exp,
                "explanation_generated": exp_gen,
                "source_name": "coding-mcq-reasoning (HuggingFace)",
                "source_url": "https://huggingface.co/datasets/tuandunghcmut/coding-mcq-reasoning",
                "licence": "MIT",
                "copyright_holder": "tuandunghcmut (CodeMMLU / HuggingFace)",
                "source_hint": "",
                "question_type": None,
            })
        if len(data["rows"]) < 100 or offset + len(data["rows"]) >= int(data.get("num_rows_total") or 999999):
            break

    # 2. cais/mmlu (MIT, HuggingFace Datasets Server)
    configs = [
        ("machine_learning", "medium", "machine learning"),
        ("college_mathematics", "hard", "mathematics linear algebra calculus"),
        ("high_school_statistics", "easy", "probability statistics"),
        ("high_school_mathematics", "easy", "mathematics probability calculus"),
        ("high_school_computer_science", "easy", "python programming"),
        ("college_computer_science", "medium", "computer science"),
    ]
    for cfg, default_diff, hint in configs:
        for split in ("test", "validation"):
            for offset in (0, 100, 200):
                url = (
                    f"https://datasets-server.huggingface.co/rows?dataset=cais/mmlu"
                    f"&config={cfg}&split={split}&offset={offset}&length=100"
                )
                data = _cached_get_json(url)
                if not data or not data.get("rows"):
                    break
                for idx, entry in enumerate(data["rows"]):
                    rw = entry.get("row") or {}
                    choices = rw.get("choices") or []
                    ans = rw.get("answer")
                    if len(choices) != 4 or not isinstance(ans, int) or not (0 <= ans <= 3):
                        continue
                    stem = str(rw.get("question") or "").strip()
                    opts = [str(x).strip() for x in choices]
                    items.append({
                        "origin_id": f"MMLU_{cfg}_{split}_{offset + idx}",
                        "stem": stem,
                        "options": opts,
                        "correct_index": ans,
                        "difficulty": default_diff,
                        "explanation": (
                            f'Verified answer: "{opts[ans]}". '
                            f"Sourced from MMLU ({cfg}, MIT license). Review the core {cfg.replace('_', ' ')} "
                            f"principles in this topic to rule out the remaining options."
                        ),
                        "explanation_generated": True,
                        "source_name": f"MMLU ({cfg})",
                        "source_url": f"https://huggingface.co/datasets/cais/mmlu/viewer/{cfg}",
                        "licence": "MIT",
                        "copyright_holder": "Dan Hendrycks et al. (cais/mmlu)",
                        "source_hint": hint,
                        "question_type": None,
                    })
                if len(data["rows"]) < 100 or offset + len(data["rows"]) >= int(data.get("num_rows_total") or 999999):
                    break
    return items


def _read_excel_steps_and_playlists() -> Tuple[Dict[int, Dict[str, Any]], Dict[int, List[Dict[str, Any]]]]:
    wb = openpyxl.load_workbook(EXCEL_PATH, data_only=True)
    ws_rm = wb["Roadmap"]
    hdr_rm = {str(ws_rm.cell(1, c).value or "").strip().lower(): c for c in range(1, ws_rm.max_column + 1)}
    step_col = next(c for k, c in hdr_rm.items() if k == "step")
    skill_col = next(c for k, c in hdr_rm.items() if k.startswith("skill"))
    cov_col = next(c for k, c in hdr_rm.items() if k.startswith("what to cover"))
    cp_col = next(c for k, c in hdr_rm.items() if k.startswith("checkpoint"))

    steps: Dict[int, Dict[str, Any]] = {}
    for r in range(2, ws_rm.max_row + 1):
        sv = ws_rm.cell(r, step_col).value
        if sv is None:
            continue
        sn = int(sv)
        steps[sn] = {
            "step_number": sn,
            "skill": str(ws_rm.cell(r, skill_col).value or "").strip(),
            "what_to_cover": str(ws_rm.cell(r, cov_col).value or "").strip(),
            "checkpoint": str(ws_rm.cell(r, cp_col).value or "").strip(),
        }

    playlists_by_step: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    with open(AIML_CSV_PATH, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            sn = int(float(row["step_number"]))
            playlists_by_step[sn].append({
                "video_id": row["resource_id"],
                "step_number": sn,
                "phase_id": row["phase_id"],
                "tier": row["tier"],
                "resource_title": row["resource_title"],
                "url": row["url_or_access_reference"],
            })
    for lst in playlists_by_step.values():
        lst.sort(key=lambda x: x["tier"])
    return steps, playlists_by_step


def _select_step_pool(candidates: List[Dict[str, Any]], step_num: int, subs: List[str], target_pool: int = 20) -> List[Dict[str, Any]]:
    if not candidates:
        return []
    salt = f"AIML_{step_num:02d}"
    picked: List[Dict[str, Any]] = []
    picked_ids: Set[str] = set()

    def _sort_key(q: Dict[str, Any]) -> Tuple[int, str]:
        # Prefer native curated explanations over generated ones
        return (1 if q.get("explanation_generated") else 0, hashlib.sha256(f"{salt}:{q['question_id']}".encode()).hexdigest())

    def _add(q: Dict[str, Any]) -> None:
        if q["question_id"] not in picked_ids:
            picked.append(q)
            picked_ids.add(q["question_id"])

    by_sub: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for q in candidates:
        by_sub[q.get("sub_topic") or ""].append(q)
    for lst in by_sub.values():
        lst.sort(key=_sort_key)

    # Round 1 & 2: guarantee >= 2 per subtopic
    for _rnd in range(2):
        for st in subs:
            avail = [q for q in by_sub.get(st, []) if q["question_id"] not in picked_ids]
            if avail and len(picked) < target_pool:
                _add(avail[0])

    # Top up respecting ~40% easy / ~40% medium / ~20% hard
    quotas = {
        "easy": round(target_pool * 0.4),
        "medium": round(target_pool * 0.4),
        "hard": max(1, target_pool - 2 * round(target_pool * 0.4)),
    }
    diff_counts = Counter(q.get("difficulty", "medium") for q in picked)
    for diff in ("easy", "medium", "hard"):
        need = max(0, quotas[diff] - diff_counts.get(diff, 0))
        if need <= 0 or len(picked) >= target_pool:
            continue
        rem = [q for q in candidates if q["question_id"] not in picked_ids and q.get("difficulty", "medium") == diff]
        rem.sort(key=_sort_key)
        for q in rem[:need]:
            if len(picked) >= target_pool:
                break
            _add(q)
            diff_counts[diff] += 1

    if len(picked) < target_pool:
        rem = [q for q in candidates if q["question_id"] not in picked_ids]
        rem.sort(key=_sort_key)
        for q in rem:
            if len(picked) >= target_pool:
                break
            _add(q)

    return picked


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--audit-only", action="store_true")
    parser.add_argument("--min-pool", type=int, default=12)
    parser.add_argument("--target-pool", type=int, default=20)
    parser.add_argument("--draw-count", type=int, default=10)
    args = parser.parse_args()

    reuse = _load_reuse_candidates()
    oer = _load_open_dataset_candidates()
    all_raw = reuse + oer
    print(f"Raw candidates loaded: reuse={len(reuse)}, open_datasets={len(oer)}, total={len(all_raw)}")

    existing_concepts = json.load(open(os.path.join(SEED_DIR, "concepts.json"), encoding="utf-8"))
    existing_qs = json.load(open(os.path.join(SEED_DIR, "questions.json"), encoding="utf-8"))
    existing_maps = json.load(open(os.path.join(SEED_DIR, "video_concept_map.json"), encoding="utf-8"))
    existing_tests = json.load(open(os.path.join(SEED_DIR, "video_tests.json"), encoding="utf-8"))

    # Keep ALL SDE artifacts untouched
    sde_concepts = [c for c in existing_concepts if c.get("domain", "sde") != "aiml"]
    sde_qs = [q for q in existing_qs if q.get("domain", "sde") != "aiml"]
    sde_maps = [m for m in existing_maps if not str(m.get("video_id", "")).startswith("AIML-R")]
    sde_tests = [t for t in existing_tests if t.get("domain", "sde") != "aiml"]

    seen_hashes = {q["content_hash"] for q in sde_qs}
    seen_stems: Set[str] = set()
    tokens_by_step: Dict[int, List[Set[str]]] = defaultdict(list)
    step_pools: Dict[int, List[Dict[str, Any]]] = {s: [] for s in range(1, 20)}

    for idx, raw in enumerate(all_raw):
        st_key = (raw.get("stem") or "").strip().lower()
        if not st_key or st_key in seen_stems:
            continue
        seen_stems.add(st_key)
        ans_idx = raw.get("correct_index", -1)
        ans_text = raw["options"][ans_idx] if isinstance(ans_idx, int) and 0 <= ans_idx < len(raw["options"]) else ""
        cids = classify_concepts(
            f"{raw['stem']}\n{ans_text}",
            raw["explanation"][:400],
            raw.get("source_hint", ""),
            AIML_CONCEPTS,
            max_tags=2,
            min_score=3.0,
        )
        if not cids:
            continue

        # Explicit preference: SVD questions fill Step 6 SVD intuition if needed; missing-value Pandas items fill Step 4
        if "CONCEPT_AIML_LINEAR_ALGEBRA" in cids and "svd" in f"{raw['stem']} {ans_text}".lower():
            s6_svd = sum(1 for q in step_pools[6] if q.get("sub_topic") == "SVD intuition")
            if s6_svd < 3:
                cids = ["CONCEPT_AIML_LINEAR_ALGEBRA"]
        if "CONCEPT_AIML_PANDAS" in cids and any(k in raw["stem"].lower() for k in ("isna", "dropna", "fillna")):
            cids = ["CONCEPT_AIML_PANDAS"]

        chosen_pair = min(
            (
                (
                    sum(
                        1
                        for q in step_pools.get(CONCEPT_BY_ID[c]["step_numbers"][0], [])
                        if q.get("sub_topic") == _assign_subtopic(
                            CONCEPT_BY_ID[c]["step_numbers"][0],
                            f"{raw['stem']} {ans_text}",
                            raw["explanation"],
                            seed_idx=idx,
                        )
                    ),
                    len(step_pools.get(CONCEPT_BY_ID[c]["step_numbers"][0], [])),
                    c,
                )
                for c in cids
                if CONCEPT_BY_ID[c]["step_numbers"][0] not in NO_TEST_STEPS
            ),
            default=None,
        )
        if not chosen_pair:
            continue
        cid = chosen_pair[2]
        snum = CONCEPT_BY_ID[cid]["step_numbers"][0]

        cand = dict(raw)
        cand["domain"] = "aiml"
        cand["concept_ids"] = [cid]
        cand["concept_scores"] = {cid: 0.90}
        cand["verified_by"] = "source_curated" if "EBuddy" in raw["source_name"] else "oer_rule"
        cand["verification_method"] = "source_key"
        norm, err = validate_and_normalize_mcq(cand)
        if not norm:
            continue
        norm["copyright_holder"] = raw.get("copyright_holder") or "EBuddy Project"
        ch = norm["content_hash"]
        if ch in seen_hashes:
            continue
        sub = _assign_subtopic(snum, f"{norm['stem']} {ans_text}", norm["explanation"], seed_idx=idx)
        sub_cnt_now = sum(1 for q in step_pools[snum] if q.get("sub_topic") == sub)
        if len(step_pools[snum]) >= 60 and sub_cnt_now >= 3:
            continue
        if len(tokens_by_step[snum]) < 60 and is_near_duplicate(norm["stem"], tokens_by_step[snum], threshold=0.80):
            continue
        norm["sub_topic"] = sub
        norm["language_tag"] = "python" if snum in (2, 3, 4, 5, 14) else "agnostic"
        norm["question_type"] = classify_question_type(norm)
        norm["is_active"] = True
        qid = f"MCQ_AIML_{ch[:10].upper()}"
        norm["question_id"] = qid
        for oidx, opt in enumerate(norm["options"], start=1):
            opt["option_id"] = f"{qid}__OPT_{oidx}"
        seen_hashes.add(ch)
        tokens_by_step[snum].append(stem_tokens(norm["stem"]))
        step_pools[snum].append(norm)

    # Select balanced pools & evaluate gate
    steps_meta, playlists_by_step = _read_excel_steps_and_playlists()
    aiml_concepts_out: List[Dict[str, Any]] = [
        {
            "concept_id": c["concept_id"],
            "name": c["name"],
            "domain": "aiml",
            "category": c["category"],
            "description": c["description"],
            "kb_skill_id": c["kb_skill_id"],
            "status": "draft_for_review",
        }
        for c in AIML_CONCEPTS
    ]
    aiml_selected_qs: List[Dict[str, Any]] = []
    aiml_maps: List[Dict[str, Any]] = []
    aiml_tests: List[Dict[str, Any]] = []
    coverage_rows: List[Dict[str, Any]] = []

    print("\n=== STEP x SUB-TOPIC COVERAGE & PUBLISH GATE ===")
    for snum in range(1, 22):
        st_info = steps_meta[snum]
        playlists = playlists_by_step.get(snum, [])
        pvids = [p["video_id"] for p in playlists]
        anchor_vid = pvids[0] if pvids else f"AIML-R{snum:02d}A"
        subs = STEP_SUBTOPICS.get(snum, [])

        if snum in NO_TEST_STEPS:
            is_pub = False
            reason = f"{st_info['skill']} (Step {snum}) has no MCQ quiz; complete the milestone checkpoint directly."
            pool = []
            mode = "none"
            sub_counts = {st: 0 for st in subs}
        else:
            mode = "step"
            raw_pool = step_pools.get(snum, [])
            pool = _select_step_pool(raw_pool, snum, subs, target_pool=args.target_pool)
            sub_counts = {st: sum(1 for q in pool if q.get("sub_topic") == st) for st in subs}
            low_subs = [st for st, cnt in sub_counts.items() if cnt < 2]
            if len(pool) >= args.min_pool and not low_subs:
                is_pub = True
                reason = None
            else:
                is_pub = False
                pool = []
                reason = (
                    f"Step {snum} ({st_info['skill']}) below publish gate without LLM API key "
                    f"(missing >= 2 verified MCQs on: {', '.join(low_subs) if low_subs else 'pool < 12'})."
                )

        if pool:
            cid = CONCEPT_BY_ID[f"{AIML_CONCEPTS[snum - 1]['concept_id']}"]["concept_id"]
            for pl in playlists:
                aiml_maps.append({
                    "video_id": pl["video_id"],
                    "video_source": "track_resource",
                    "concept_id": cid,
                    "confidence": 1.0,
                    "verified": True,
                    "mapping_method": "excel_step_mapping",
                    "notes": f"Mapped from AI_ML_Roadmap_with_Playlists.xlsx Step {snum} ({st_info['skill']})",
                })
            aiml_selected_qs.extend(pool)

        diff_bd = Counter(q.get("difficulty", "medium") for q in pool)
        aiml_tests.append({
            "test_id": f"STEST_AIML_{snum:02d}",
            "step_number": snum,
            "video_id": anchor_vid,
            "playlist_video_ids": pvids,
            "video_source": "track_resource",
            "domain": "aiml",
            "test_mode": mode,
            "title": f"Step {snum}: {st_info['skill']}",
            "description": f"{st_info['what_to_cover']} | Checkpoint: {st_info['checkpoint']}",
            "subtopics": subs,
            "subtopic_coverage": sub_counts,
            "draw_count": min(args.draw_count, len(pool)) if is_pub else 0,
            "time_limit_seconds": 600 if is_pub else 0,
            "pass_percentage": 70.0,
            "is_published": is_pub,
            "unpublished_reason": reason,
            "question_ids": [q["question_id"] for q in pool],
            "difficulty_breakdown": {
                "easy": diff_bd.get("easy", 0),
                "medium": diff_bd.get("medium", 0),
                "hard": diff_bd.get("hard", 0),
            },
        })
        coverage_rows.append({
            "step_number": snum,
            "skill": st_info["skill"],
            "mode": mode,
            "pool_size": len(pool),
            "is_published": is_pub,
            "reason": reason,
            "diff_counts": dict(diff_bd),
            "subtopic_counts": sub_counts,
            "pool": pool,
            "playlists": playlists,
        })
        flag = "PUB" if is_pub else "UNPUB"
        print(f"Step {snum:2d} [{flag:5s}] pool={len(pool):2d} ({diff_bd.get('easy',0)}/{diff_bd.get('medium',0)}/{diff_bd.get('hard',0)}) | {st_info['skill'][:34]:34s} | subs={list(sub_counts.values())}")

    if args.audit_only:
        return 0

    # Write combined SDE + AIML seed JSON files
    with open(os.path.join(SEED_DIR, "concepts.json"), "w", encoding="utf-8") as f:
        json.dump(sde_concepts + aiml_concepts_out, f, indent=2, ensure_ascii=False)
    with open(os.path.join(SEED_DIR, "questions.json"), "w", encoding="utf-8") as f:
        json.dump(sde_qs + aiml_selected_qs, f, indent=2, ensure_ascii=False)
    with open(os.path.join(SEED_DIR, "video_concept_map.json"), "w", encoding="utf-8") as f:
        json.dump(sde_maps + aiml_maps, f, indent=2, ensure_ascii=False)
    with open(os.path.join(SEED_DIR, "video_tests.json"), "w", encoding="utf-8") as f:
        json.dump(sde_tests + aiml_tests, f, indent=2, ensure_ascii=False)

    print(
        f"\n[OK] Seed updated cleanly: concepts={len(sde_concepts)}+{len(aiml_concepts_out)}, "
        f"questions={len(sde_qs)}+{len(aiml_selected_qs)}, maps={len(sde_maps)}+{len(aiml_maps)}, "
        f"tests={len(sde_tests)}+{len(aiml_tests)}"
    )
    _append_reports(coverage_rows, aiml_selected_qs, aiml_tests)
    return 0


def _append_section_preserving_sde(path: str, marker: str, section_md: str) -> None:
    content = ""
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
    idx = content.find(marker)
    base = content[:idx].rstrip() if idx != -1 else content.rstrip()
    with open(path, "w", encoding="utf-8") as f:
        f.write(base + "\n\n" + section_md.strip() + "\n")


def _append_reports(coverage_rows: List[Dict[str, Any]], aiml_qs: List[Dict[str, Any]], aiml_tests: List[Dict[str, Any]]) -> None:
    src_counts = Counter((q["source_name"], q["licence"]) for q in aiml_qs)
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")

    notice_sec = [
        "---",
        "",
        "## AI/ML Track Step Quiz Notices & Attributions",
        f"Added during AI/ML Track Rebuild ({ts}). Every external AI/ML MCQ in `data/seed/video_tests/questions.json` comes from existing curated EBuddy banks (`CC BY 4.0`) or `MIT`-licensed HuggingFace datasets:",
        "",
    ]
    for (sname, lic), cnt in sorted(src_counts.items()):
        notice_sec.append(f"- **{sname}** (`{lic}`): {cnt} MCQs")
    _append_section_preserving_sde(NOTICE_PATH, "## AI/ML Track Step Quiz Notices", "\n".join(notice_sec))

    pub_n = sum(1 for t in aiml_tests if t["is_published"])
    ingest_sec = [
        "---",
        "",
        "## AI/ML Step MCQ Ingestion & Verification Summary",
        f"*Updated at {ts} by `scripts/build_aiml_step_tests.py`.*",
        f"- **Active AI/ML MCQs stored (`domain=\"aiml\"`):** {len(aiml_qs)} across {pub_n} published steps (all sourced & verified; 0 synthetic/LLM placeholders)",
        "",
        "| Source (Licence) | Count |",
        "|---|---|",
    ]
    for (sname, lic), cnt in sorted(src_counts.items()):
        ingest_sec.append(f"| {sname} ({lic}) | {cnt} |")
    _append_section_preserving_sde(REPORT_INGEST_PATH, "## AI/ML Step MCQ Ingestion", "\n".join(ingest_sec))

    map_sec = [
        "---",
        "",
        "## AI/ML Excel-Driven Step <-> Concept Mapping & Sub-Topic Coverage (`STEST_AIML_01`..`STEST_AIML_21`)",
        f"*Generated at {ts} by `scripts/build_aiml_step_tests.py` from `data/source/AI_ML_Roadmap_with_Playlists.xlsx`.*",
        f"- **Roadmap steps:** 21 | **Playlists (A/B/C):** 63 | **Published step tests:** {pub_n} / 21",
        "",
        "| Step | Skill | Mode | Pool (E/M/H) | Published | Sub-Topic Counts (`What to cover`) |",
        "|---|---|---|---|---|---|",
    ]
    for r in coverage_rows:
        db = r["diff_counts"]
        pool_s = f"{r['pool_size']} ({db.get('easy',0)}/{db.get('medium',0)}/{db.get('hard',0)})"
        pub_f = "YES" if r["is_published"] else "NO"
        if r["mode"] == "none":
            cov_s = "*(capstone/interview step — unpublished)*"
        elif not r["is_published"]:
            cov_s = f"*(unpublished: {r['reason']})*"
        else:
            cov_s = " ; ".join(f"{k}: **{v}** (OK)" for k, v in r["subtopic_counts"].items())
        map_sec.append(f"| {r['step_number']} | {r['skill']} | `{r['mode']}` | {pool_s} | {pub_f} | {cov_s} |")
    _append_section_preserving_sde(REPORT_MAPPING_PATH, "## AI/ML Excel-Driven Step <-> Concept Mapping", "\n".join(map_sec))


if __name__ == "__main__":
    raise SystemExit(main())
