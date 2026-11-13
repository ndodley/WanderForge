from rest_framework.permissions import BasePermission


class IsOwnerForWrites(BasePermission):
    owner_actions = {"update", "partial_update", "destroy"}

    def has_object_permission(self, request, view, obj):
        if view.action in self.owner_actions:
            return obj.owner_id == request.user.id
        return True
