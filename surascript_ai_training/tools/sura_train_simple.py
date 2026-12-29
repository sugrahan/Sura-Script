#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
surascript_ai_training/tools/sura_train_simple.py
-------------------------------------------------
Basit karakter seviyesinde Sura Script dil modeli eğiticisi.

Telefondaki mevcut kurulumla uyumludur (numpy tabanlı, char-level LM).
corpus.json dosyasını okur, modeli eğitir ve best_model.npz olarak kaydeder.

Kullanım:
    python3 sura_train_simple.py [corpus.json] [model.npz] [epochs]

Örnek:
    python3 sura_train_simple.py \
        surascript_ai_training/08_finetune_format/corpus.json \
        best_model.npz 10
"""

import json
import math
import sys
import time

import numpy as np


def load_corpus(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def encode(text, stoi):
    return np.array([stoi.get(ch, 0) for ch in text], dtype=np.int64)


def decode(ids, itos):
    return "".join(itos.get(int(i), "") for i in ids)


def softmax(x):
    x = x - np.max(x, axis=-1, keepdims=True)
    e = np.exp(x)
    return e / e.sum(axis=-1, keepdims=True)


def cross_entropy(logits, targets):
    probs = softmax(logits)
    n = targets.shape[0]
    return -np.mean(np.log(probs[np.arange(n), targets] + 1e-12))


class CharLM:
    """Küçük karakter seviyesinde dil modeli (embed + tek gizli katman)."""

    def __init__(self, vocab_size, embed_dim=64, hidden_dim=256, context_size=32, lr=0.003):
        self.vocab_size = vocab_size
        self.embed_dim = embed_dim
        self.hidden_dim = hidden_dim
        self.context_size = context_size
        self.lr = lr

        # Ağırlıklar (Xavier başlatma)
        self.W_e = np.random.randn(vocab_size, embed_dim) * np.sqrt(1.0 / vocab_size)
        self.W_h = np.random.randn(context_size * embed_dim, hidden_dim) * np.sqrt(1.0 / (context_size * embed_dim))
        self.b_h = np.zeros(hidden_dim)
        self.W_o = np.random.randn(hidden_dim, vocab_size) * np.sqrt(1.0 / hidden_dim)
        self.b_o = np.zeros(vocab_size)

    def forward(self, x):
        # x: (batch, context) -> (batch, context*embed)
        e = self.W_e[x]  # (batch, context, embed)
        e = e.reshape(x.shape[0], -1)
        h = np.tanh(e @ self.W_h + self.b_h)  # (batch, hidden)
        logits = h @ self.W_o + self.b_o  # (batch, vocab)
        return logits, h, e

    def backward(self, x, targets, logits, h, e):
        n = x.shape[0]
        probs = softmax(logits)
        probs[np.arange(n), targets] -= 1.0
        dlogits = probs / n

        dW_o = h.T @ dlogits
        db_o = dlogits.sum(axis=0)
        dh = dlogits @ self.W_o.T
        dh *= (1 - h * h)
        dW_h = e.T @ dh
        db_h = dh.sum(axis=0)
        de = dh @ self.W_h.T
        de = de.reshape(x.shape[0], self.context_size, self.embed_dim)

        # Embed gradient
        dW_e = np.zeros_like(self.W_e)
        np.add.at(dW_e, x.reshape(-1), de.reshape(-1, self.embed_dim))

        # Güncelleme
        self.W_o -= self.lr * dW_o
        self.b_o -= self.lr * db_o
        self.W_h -= self.lr * dW_h
        self.b_h -= self.lr * db_h
        self.W_e -= self.lr * dW_e

        return cross_entropy(logits, targets)

    def save(self, path):
        np.savez(path,
                 W_e=self.W_e, W_h=self.W_h, b_h=self.b_h,
                 W_o=self.W_o, b_o=self.b_o,
                 vocab_size=self.vocab_size, embed_dim=self.embed_dim,
                 hidden_dim=self.hidden_dim, context_size=self.context_size,
                 lr=self.lr)
        print(f"[OK] Model kaydedildi: {path}")


def train(corpus_path, model_path, epochs=10, batch_size=64):
    corpus = load_corpus(corpus_path)
    stoi = corpus["stoi"]
    itos = corpus["itos"]
    vocab_size = corpus["vocab_size"]
    context_size = corpus.get("context_size", 32)

    train_ids = encode(corpus["train"], stoi)
    val_ids = encode(corpus["val"], stoi)

    model = CharLM(vocab_size, context_size=context_size)

    best_val = float("inf")
    for epoch in range(1, epochs + 1):
        t0 = time.time()
        # Karıştır
        perm = np.random.permutation(len(train_ids) - context_size)
        train_losses = []

        for i in range(0, len(perm), batch_size):
            idx = perm[i:i + batch_size]
            x = np.stack([train_ids[j:j + context_size] for j in idx])
            y = train_ids[idx + context_size]
            logits, h, e = model.forward(x)
            loss = model.backward(x, y, logits, h, e)
            train_losses.append(loss)

        # Doğrulama
        val_losses = []
        for j in range(0, len(val_ids) - context_size, batch_size):
            x = np.stack([val_ids[k:k + context_size] for k in range(j, min(j + batch_size, len(val_ids) - context_size))])
            if x.shape[0] == 0:
                continue
            y = val_ids[j + context_size: j + context_size + x.shape[0]]
            logits, h, e = model.forward(x)
            val_losses.append(cross_entropy(logits, y))

        train_loss = float(np.mean(train_losses)) if train_losses else float("nan")
        val_loss = float(np.mean(val_losses)) if val_losses else float("nan")
        ppl = math.exp(min(val_loss, 20))
        dt = time.time() - t0

        print(f"Epoch {epoch:2d} | train {train_loss:.4f} | val {val_loss:.4f} | ppl {ppl:.1f} | lr {model.lr:.5f} | {dt:.1f}s")

        model.lr *= 0.85  # learning rate azaltma

        if val_loss < best_val:
            best_val = val_loss
            model.save(model_path)
            print(f"   -> en iyi model kaydedildi (val={val_loss:.4f})")

    print(f"===== EĞİTİM TAMAMLANDI =====\nEn iyi val loss: {best_val:.4f}\nModel dosyası: {model_path}")


if __name__ == "__main__":
    corpus_path = sys.argv[1] if len(sys.argv) > 1 else "surascript_ai_training/08_finetune_format/corpus.json"
    model_path = sys.argv[2] if len(sys.argv) > 2 else "best_model.npz"
    epochs = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    train(corpus_path, model_path, epochs)
