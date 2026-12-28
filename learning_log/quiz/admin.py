from django.contrib import admin

from .models import QuizAnswer, QuizMatch, QuizMatchQuestion, QuizQuestion


@admin.register(QuizQuestion)
class QuizQuestionAdmin(admin.ModelAdmin):
    list_display = ('text', 'family', 'category', 'difficulty', 'active')
    list_filter = ('family', 'category', 'difficulty', 'active')
    search_fields = ('text', 'key')


@admin.register(QuizMatch)
class QuizMatchAdmin(admin.ModelAdmin):
    list_display = ('family', 'player1', 'player2', 'status', 'updated_at')
    list_filter = ('family', 'status')
    search_fields = ('player1__username', 'player2__username')


@admin.register(QuizMatchQuestion)
class QuizMatchQuestionAdmin(admin.ModelAdmin):
    list_display = ('match', 'question', 'position')
    list_filter = ('match__family',)


@admin.register(QuizAnswer)
class QuizAnswerAdmin(admin.ModelAdmin):
    list_display = ('match', 'match_question', 'player', 'is_correct')
    list_filter = ('match__family', 'is_correct')
    search_fields = ('player__username',)
