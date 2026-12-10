"""equipe-atende — equipe de agentes que tria mensagens de clientes,
redige a resposta e só envia com aprovação humana.
"""

from .config import load_settings
from .pipeline import process_inbox, process_message
from .queue import ApprovalQueue, DryRunSender

__all__ = ["ApprovalQueue", "DryRunSender", "load_settings", "process_inbox", "process_message"]
__version__ = "1.0.0"
