"""CLI: train_imitation."""

from __future__ import annotations

import argparse

from ril_biscope.rl.policies import NeuralPolicyStub
from ril_biscope.training.imitation import ImitationTrainer, ImitationTrainingConfig
from ril_biscope.training.replay_buffer import ReplayBuffer


def main() -> None:
    parser = argparse.ArgumentParser(description="Train imitation policy from replay buffer")
    parser.add_argument("--dataset", default=None)
    parser.add_argument("--output-dir", default="outputs/imitation")
    args = parser.parse_args()

    dataset = ReplayBuffer.load(args.dataset) if args.dataset else ReplayBuffer()
    trainer = ImitationTrainer(NeuralPolicyStub(), ImitationTrainingConfig(output_dir=args.output_dir))
    print(trainer.train(dataset))


if __name__ == "__main__":
    main()
