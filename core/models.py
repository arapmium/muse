"""core/models.py"""
from dataclasses import dataclass, field
from typing import List

@dataclass
class Result:
    email:           str
    success:         bool = False
    session_token:   str  = ""
    first_name:      str  = ""
    last_name:       str  = ""
    date_of_birth:   str  = ""
    invite_redeemed: bool = False
    error:           str  = ""
    steps_completed: List[str] = field(default_factory=list)

    def summary(self) -> str:
        if self.success:
            return (f"SUCCESS {self.email}\n"
                    f"  Name    : {self.first_name} {self.last_name}\n"
                    f"  DOB     : {self.date_of_birth}\n"
                    f"  Session : {self.session_token[:40]}...\n"
                    f"  Invite  : {'REDEEMED' if self.invite_redeemed else 'NOT redeemed'}")
        return f"FAILED  {self.email} | {self.error}"
