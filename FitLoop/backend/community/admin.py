from django.contrib import admin

from .models import Comment, CommunityPost, PostLike


@admin.register(CommunityPost)
class CommunityPostAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "author", "workout_session", "show_set_details", "created_at")
    search_fields = ("title", "content")


admin.site.register([PostLike, Comment])
