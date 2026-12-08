from app.models import ListingStatus


_ALLOWED_TRANSITIONS = {
    ListingStatus.draft: frozenset({ListingStatus.submitted}),
    ListingStatus.submitted: frozenset({ListingStatus.verified, ListingStatus.rejected}),
    ListingStatus.rejected: frozenset({ListingStatus.draft}),
    ListingStatus.verified: frozenset(),
}


def can_transition(current: ListingStatus, target: ListingStatus) -> bool:
    return target in _ALLOWED_TRANSITIONS[current]
