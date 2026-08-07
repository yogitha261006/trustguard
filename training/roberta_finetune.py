#!/usr/bin/env python
import argparse
import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.review_agent.models.train import run_training

def main():
    parser = argparse.ArgumentParser(description="Fine-tune RoBERTa for Fake Review Detection")
    parser.add_argument("--dataset-path", type=str, default=None, help="Path to training dataset CSV/JSON")
    parser.add_argument("--output-dir", type=str, default="/app/model_artifacts/roberta_fake_review/", help="Directory to save the fine-tuned model")
    parser.add_argument("--n-trials", type=int, default=3, help="Number of Optuna HPO trials")
    
    args = parser.parse_args()
    
    print(f"Starting fine-tuning with dataset: {args.dataset_path}")
    print(f"Output directory: {args.output_dir}")
    print(f"HPO trials: {args.n_trials}")
    
    best_params = run_training(
        dataset_path=args.dataset_path,
        output_dir=args.output_dir,
        n_trials=args.n_trials
    )
    
    print("Fine-tuning completed successfully.")
    print("Best hyperparameters:")
    for k, v in best_params.items():
        print(f"  {k}: {v}")

if __name__ == "__main__":
    main()
