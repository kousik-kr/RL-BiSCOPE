"""Neural masked candidate policy."""

from __future__ import annotations

from typing import Sequence

from ril_biscope.rl.action_space import CandidateAction
from ril_biscope.rl.policies import Policy

try:  # pragma: no cover - exercised only when torch is installed.
    import torch
    from torch import nn
except Exception:  # pragma: no cover
    torch = None
    nn = object  # type: ignore[assignment]


class NeuralCandidatePolicy(nn.Module if torch is not None else object, Policy):
    """MLP scoring one scalar logit per candidate with strict masking."""

    def __init__(self, input_dim: int, hidden_dim: int = 64):
        if torch is None:
            raise ImportError("NeuralCandidatePolicy requires the optional 'torch' dependency")
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1),
        )

    def forward(self, candidate_features, mask):  # type: ignore[override]
        """Return masked logits with shape `[batch, candidates]`."""
        logits = self.network(candidate_features).squeeze(-1)
        return logits.masked_fill(~mask.bool(), -1e9)

    def select_action(
        self,
        state: Sequence[Sequence[float]],
        mask: Sequence[bool],
        candidates: Sequence[CandidateAction],
        *,
        sampling: bool = False,
    ) -> int:
        """Select a valid action id using greedy or sampling inference."""
        if torch is None:
            raise ImportError("NeuralCandidatePolicy requires torch")
        if not any(mask):
            raise ValueError("NeuralCandidatePolicy received an all-masked action set")
        with torch.no_grad():
            features = torch.tensor([state], dtype=torch.float32)
            mask_tensor = torch.tensor([mask], dtype=torch.bool)
            logits = self.forward(features, mask_tensor)[0]
            if sampling:
                probs = torch.softmax(logits, dim=-1)
                index = int(torch.multinomial(probs, 1).item())
            else:
                index = int(torch.argmax(logits).item())
        return candidates[index].action_id

    def log_prob(self, candidate_features, mask, action_indices):
        """Return log probabilities for selected padded indices."""
        logits = self.forward(candidate_features, mask)
        log_probs = torch.log_softmax(logits, dim=-1)
        return log_probs.gather(1, action_indices.view(-1, 1)).squeeze(1)

    def entropy(self, candidate_features, mask):
        """Return categorical entropy under the masked logits."""
        logits = self.forward(candidate_features, mask)
        probs = torch.softmax(logits, dim=-1)
        log_probs = torch.log_softmax(logits, dim=-1)
        return -(probs * log_probs).sum(dim=-1)
