"""The library API: `/api/v1/library/` and `/api/v1/library/<id>/`.

Sign-in is the Hub's API token only (`Authorization: Token <key>`, api.authentication):
no session, so no cookies and nothing for CSRF to protect. The views are thin: browsing
is filter_library() and saving is save_to_library(), the same functions the library page
uses, and every entry is looked up through the caller's own (`SavedAsset.objects.for_user`),
so another member's entry is a 404 for every method, never a 403.
"""

from django.urls import reverse
from rest_framework import generics, status
from rest_framework.response import Response

from api.views import RefusalThrottleMixin
from providers import ProviderError

from .library import LibraryParams, filter_library, save_to_library, status_history
from .models import SavedAsset, StatusChange
from .serializers import LibraryEntrySerializer, NewLibraryEntrySerializer

ALREADY_SAVED_MESSAGE = "Already in your library."


def entries_for(user):
    """`user`'s own library entries, with what the API shows of each. The only queryset the
    entry endpoint reads, so no id reaches anyone else's."""
    return (
        SavedAsset.objects.for_user(user)
        .with_community_rating()
        .select_related("asset")
        .prefetch_related("asset__tags", status_history())
    )


class LibraryAPI(RefusalThrottleMixin, generics.ListCreateAPIView):
    """Your library.

    GET lists your entries with the library page's parameters: q, type,
    provider, status and tag (each may repeat), min_rating, sort (newest,
    oldest, title, rating, community) and page, 12 to a page. Bad values
    fall back to the defaults, as on the page.

    POST saves an asset: provider and external_id, plus optional notes,
    rating and status. An asset already in your library is a 400 ("Already
    in your library."); a provider failure is a 502 with its message.
    """

    serializer_class = LibraryEntrySerializer

    def get_serializer_class(self):
        return (
            NewLibraryEntrySerializer
            if self.request.method == "POST"
            else super().get_serializer_class()
        )

    def list(self, request, *args, **kwargs):
        results = filter_library(request.user, request.query_params)
        page = results.page
        next_page = page.next_page_number() if page.has_next() else None
        previous_page = page.previous_page_number() if page.has_previous() else None
        return Response(
            {
                "count": page.paginator.count,
                "page": page.number,
                "num_pages": page.paginator.num_pages,
                "next": self._page_url(results.params, next_page),
                "previous": self._page_url(results.params, previous_page),
                "results": self.get_serializer(page.object_list, many=True).data,
            }
        )

    def _page_url(self, params: LibraryParams, page: int | None) -> str | None:
        """The API URL for another page of the same parameters, or None."""
        if page is None:
            return None
        path = reverse("api:library_list")
        return self.request.build_absolute_uri(f"{path}?{params.query_string(page)}")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review = dict(serializer.validated_data)
        provider = review.pop("provider")
        external_id = review.pop("external_id")
        review["status_reason"] = review.pop("status_reason", "")
        try:
            entry, created = save_to_library(
                request.user, provider, external_id, via=StatusChange.Via.API, **review
            )
        except ProviderError as error:
            # The provider is at fault, not the request: a bad gateway, with
            # the message that's safe to show.
            return Response({"detail": str(error)}, status=status.HTTP_502_BAD_GATEWAY)
        if not created:
            return Response({"detail": ALREADY_SAVED_MESSAGE}, status=status.HTTP_400_BAD_REQUEST)
        # Read it again with its community rating, which may include the new rating.
        entry = entries_for(request.user).get(pk=entry.pk)
        return Response(LibraryEntrySerializer(entry).data, status=status.HTTP_201_CREATED)


class LibraryEntryAPI(RefusalThrottleMixin, generics.RetrieveUpdateDestroyAPIView):
    """One of your library entries.

    GET reads it. PATCH or PUT changes its notes, rating and status, and
    status_reason says why; status_change shows who set the status, when and
    why. The asset's fields are read-only and ignored. DELETE removes the entry from
    your library and from every one of your packs it's in. The shared asset
    stays for everyone else.
    """

    serializer_class = LibraryEntrySerializer

    def get_queryset(self):
        return entries_for(self.request.user)

    def perform_update(self, serializer):
        serializer.save()
        # Read it again, so the community rating includes a new rating.
        serializer.instance = self.get_object()
