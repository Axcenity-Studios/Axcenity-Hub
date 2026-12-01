"""The forum pages' copy and messages, as data."""

# The list.
TITLE = "Forums"
LEDE = "Ask, answer and share what you know about Axcenity Engine."
NEW_POST = "New post"
SIGN_IN_TO_POST = "Sign in to post"
EMPTY_TITLE = "No posts yet"
EMPTY_TEXT = "Start the first conversation: a question, a tip or something you built."
POSTS_LABEL = "Posts"
POSTS_COUNT = "{count} post"
POSTS_COUNT_PLURAL = "{count} posts"

# Finding posts: search, filters, sorting and pages (forums.listing).
CONTROLS_LABEL = "Search, filter and sort posts"
SEARCH_LABEL = "Search posts"
SEARCH_PLACEHOLDER = "Search titles and posts"
SORT_NEWEST = "Newest"
SORT_OLDEST = "Oldest"
SORT_TOP = "Top rated"
SORT_COMMENTS = "Most comments"
FILTER_POSTED = "Posted"
POSTED_ANY = "Any time"
POSTED_DAY = "Past 24 hours"
POSTED_WEEK = "Past week"
POSTED_MONTH = "Past month"
FILTER_COMMENTS = "Comments"
COMMENTS_ANY = "Any"
COMMENTS_NONE = "No comments yet"
COMMENTS_SOME = "Has comments"
FILTER_RATING = "Rating"
RATING_ANY = "Any rating"
RATING_AT_LEAST = "{score} stars and up"
PAGES_LABEL = "Pages of posts"
NO_MATCH_TITLE = "No posts match"
NO_MATCH_TEXT = "Try fewer words, or clear the search and filters."
BY = "by {author}"
EDITED = "Edited"

# A post.
BACK = "All posts"
POSTED = "Posted {when}"
EDITED_AT = "Edited {when}"
YOURS = "Your post"
EDIT = "Edit"
DELETE = "Delete"
POST_ACTIONS = "Post actions"

# The form.
CREATE_TITLE = "New post"
CREATE_LEDE = "Posts are public: anyone can read them. Only you can edit or delete yours."
EDIT_TITLE = "Edit post"
PUBLISH = "Publish"
SAVE = "Save changes"
CANCEL = "Cancel"
TITLE_LABEL = "Title"
TITLE_HELP = "A short summary of the question or topic."
BODY_LABEL = "Post"
BODY_HELP = "Plain text. Line breaks are kept."
TITLE_REQUIRED = "Give the post a title."
BODY_REQUIRED = "Write something in the post."
TITLE_TOO_LONG = "Keep the title to %(limit_value)d characters (it has %(show_value)d)."
BODY_TOO_LONG = "Keep the post to %(limit_value)d characters (it has %(show_value)d)."

# Deleting.
DELETE_TITLE = "Delete this post?"
DELETE_LEDE = "It's removed for everyone, and it can't be undone."
DELETE_CONFIRM = "Delete post"
KEEP = "Keep it"
DELETED_TITLE = "Post deleted"
DELETED_TEXT = "“{title}” is gone."

# Messages.
CREATED = "Your post is published."
SAVED = "Your changes are saved."
DELETED = "Your post was deleted."

# Limits.
COMMENT_LIMIT_REACHED = (
    "You've posted {limit} comments in the last minute. You can comment again in {wait}."
)
POST_LIMIT_REACHED = (
    "You've published {limit} posts in the last 24 hours. You can post again in {wait}."
)

# Comments.
COMMENTS_TITLE = "Comments"
NO_COMMENTS = "No comments yet."
COMMENT_LABEL = "Add a comment"
COMMENT_HELP = "Plain text. Line breaks are kept."
COMMENT_SUBMIT = "Comment"
COMMENT_REQUIRED = "Write something in the comment."
COMMENT_TOO_LONG = "Keep the comment to %(limit_value)d characters (it has %(show_value)d)."
SIGN_IN_TO_COMMENT = "Sign in to comment"
YOUR_COMMENT = "Your comment"
COMMENT_ACTIONS = "Comment actions"
COMMENTED = "Your comment is posted."
DELETE_COMMENT_TITLE = "Delete this comment?"
DELETE_COMMENT_LEDE = "It's removed for everyone, and it can't be undone."
DELETE_COMMENT_CONFIRM = "Delete comment"
COMMENT_DELETED = "Your comment was deleted."
COMMENT_BY = "Comment by {author}"
COMMENTS_COUNT = "{count} comment"
COMMENTS_COUNT_PLURAL = "{count} comments"

# Ratings.
RATING_TITLE = "Rating"
RATING_AVERAGE = "{average} out of 5"
RATING_COUNT = "{count} rating"
RATING_COUNT_PLURAL = "{count} ratings"
NO_RATINGS = "No ratings yet"
RATE_LABEL = "Rate this post"
RATE_STAR = "Rate {score} out of 5"
YOUR_RATING = "You rated it {score} out of 5."
CLEAR_RATING = "Clear my rating"
SIGN_IN_TO_RATE = "Sign in to rate"
RATE_OWN_POST = "You can't rate your own post."
RATING_OUT_OF_RANGE = "Choose from 1 to 5 stars."
RATED = "Your rating is saved."
RATING_CLEARED = "Your rating is cleared."

# Moderation, as staff see it.
STATE_HIDDEN = "Hidden"
STATE_REMOVED = "Removed"
STAFF_ONLY = "Only staff can see this."

# Reporting.
REPORT = "Report"
REPORTED = "Reported"

# Attachments: photos and text files on a post (forums.attachments).
ATTACHMENTS_LABEL = "Photos and files"
ATTACHMENTS_HELP = (
    "Optional: up to {count} in all. Photos: PNG, JPEG or WebP up to 5 MB (location and camera "
    "data are removed). Files: Markdown (.md), Luau or Lua scripts (.luau, .lua) or text "
    "(.txt) up to 256 KB."
)
ATTACHMENTS_TITLE = "Attachments"
ATTACHMENTS_TOO_MANY = "A post can have {limit} photos and files at most."
ATTACHMENTS_FULL = (
    "This post already has {count} of {limit} photos and files: remove some first, or add "
    "at most {left}."
)
ATTACHMENTS_FULL_NONE = "This post already has {limit} photos and files: remove some first."
REMOVE_LABEL = "Remove"
REMOVE_HELP = "Ticked ones are deleted when you save."
REMOVE_ONE = "Remove {name}"
DOWNLOAD = "Download"
SHOW_FILE = "Show the file"
FILE_TRUNCATED = "The first {lines} lines; download it for the rest."
PHOTO_ALT = "A photo attached to the post: {name}"
FILE_REFUSED = {
    "too_big": "“{name}” is over 256 KB: attach a smaller file.",
    "wrong_type": "“{name}” can't be attached: only photos (PNG, JPEG, WebP) and .md, .luau, .lua or .txt files.",
    "not_text": "“{name}” isn't plain text (UTF-8): only text files can be attached.",
    "empty": "“{name}” is empty.",
}
