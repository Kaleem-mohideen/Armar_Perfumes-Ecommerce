import io
import shutil
import struct
import tempfile

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from catalog.models import Product
from core.testing import make_product
from orders.models import Order, OrderItem

from . import media as media_rules
from .models import Review, ReviewMedia

AJAX = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}
BODY = "Beautiful dry-down that lasts all evening."
MEDIA_ROOT = tempfile.mkdtemp(prefix="review-media-tests-")


def buy(user, product, status=Order.Status.PENDING):
    order = Order.objects.create(user=user, email=user.email, phone_number="+91 98765 43210", full_name="Buyer",
                                 line1="1 Street", city="Pune", state="Maharashtra", postal_code="411001",
                                 status=status)
    OrderItem.objects.create(order=order, product=product, product_name=product.name, variant_label="6 ml",
                             unit_price=100, quantity=1)
    return order


def jpeg_bytes(size=(800, 600), exif=True):
    img = Image.new("RGB", size, (180, 140, 90))
    out = io.BytesIO()
    kwargs = {}
    if exif:
        data = Image.Exif()
        data[0x010F] = "SpyCam"        # Make
        data[0x0131] = "Phone Camera v1"  # Software
        data[0x8825] = {1: "N", 2: (12.0, 58.0, 0.0)}  # GPS info
        kwargs["exif"] = data.tobytes()
    img.save(out, "JPEG", **kwargs)
    return out.getvalue()


def mp4_bytes(seconds):
    """Smallest valid-looking MP4: ftyp + moov/mvhd (version 0) with the given duration."""
    ftyp = struct.pack(">I4s4sI4s", 20, b"ftyp", b"isom", 512, b"isom")
    mvhd_body = struct.pack(">B3sIIII", 0, b"\0\0\0", 0, 0, 1000, int(seconds * 1000)) + b"\0" * 80
    mvhd = struct.pack(">I4s", 8 + len(mvhd_body), b"mvhd") + mvhd_body
    moov = struct.pack(">I4s", 8 + len(mvhd), b"moov") + mvhd
    return ftyp + moov


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class ReviewTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.product, _ = make_product()
        self.user = get_user_model().objects.create_user(email="r@example.com", password="pw-123456")
        self.url = reverse("reviews:submit", args=[self.product.slug])

    def post(self, data, files=None, **extra):
        payload = {"rating": 5, "title": "Wow", "body": BODY, **data}
        if files:
            payload["media"] = files
        return self.client.post(self.url, payload, **{**AJAX, **extra})

    # --- who may review -------------------------------------------------------------
    def test_review_requires_login(self):
        response = self.client.post(self.url, {"rating": 5, "body": BODY})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(self.product.reviews.exists())

    def test_only_buyers_can_review(self):
        self.client.force_login(self.user)
        response = self.post({})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(response.json()["ok"])
        self.assertFalse(Review.objects.exists())
        # Product page explains why instead of showing the form
        page = self.client.get(self.product.get_absolute_url())
        self.assertFalse(page.context["can_review"])
        self.assertNotContains(page, 'id="review-form"')

    def test_cancelled_orders_do_not_count(self):
        buy(self.user, self.product, status=Order.Status.CANCELLED)
        self.client.force_login(self.user)
        self.assertEqual(self.post({}).status_code, 403)

    def test_delivery_can_be_required(self):
        buy(self.user, self.product, status=Order.Status.SHIPPED)
        self.client.force_login(self.user)
        with self.settings(STORE={**settings.STORE, "REVIEW_REQUIRES_DELIVERY": True}):
            self.assertEqual(self.post({}).status_code, 403)
            Order.objects.update(status=Order.Status.DELIVERED)
            self.assertEqual(self.post({}).status_code, 200)

    def test_buyer_reviews_then_edits_single_review(self):
        buy(self.user, self.product)
        self.client.force_login(self.user)
        self.assertTrue(self.post({}).json()["ok"])
        self.assertTrue(self.post({"rating": 3, "title": "Hmm", "body": "Changed my mind after a week of wear."}).json()["ok"])
        self.assertEqual(self.product.reviews.count(), 1)
        review = self.product.reviews.get()
        self.assertTrue(review.is_verified_purchase)
        annotated = Product.objects.for_listing().get(pk=self.product.pk)
        self.assertEqual((annotated.review_count, annotated.avg_rating), (1, 3))
        # A notification was created for the first review only
        self.assertEqual(self.user.notifications.filter(kind="review").count(), 1)

    def test_unchanged_resubmission_is_a_no_op(self):
        buy(self.user, self.product)
        self.client.force_login(self.user)
        self.post({})
        stamp = Review.objects.get().updated_at
        response = self.post({})
        self.assertIn("No changes", response.json()["message"])
        self.assertEqual(Review.objects.get().updated_at, stamp)

    def test_validation_errors_are_returned_per_field(self):
        buy(self.user, self.product)
        self.client.force_login(self.user)
        response = self.post({"rating": "", "body": "Too short"})
        self.assertEqual(response.status_code, 400)
        errors = response.json()["errors"]
        self.assertIn("rating", errors)
        self.assertIn("body", errors)

    def test_same_text_on_another_product_is_rejected(self):
        other, _ = make_product(name="Rose Taifi")
        Review.objects.create(product=other, user=self.user, rating=5, body=BODY)
        buy(self.user, self.product)
        self.client.force_login(self.user)
        response = self.post({"body": "  " + BODY.upper() + " "})
        self.assertEqual(response.status_code, 400)
        self.assertIn("body", response.json()["errors"])

    def test_non_ajax_fallback_redirects_with_message(self):
        buy(self.user, self.product)
        self.client.force_login(self.user)
        response = self.client.post(self.url, {"rating": 4, "body": BODY}, follow=True)
        self.assertRedirects(response, f"{self.product.get_absolute_url()}#reviews", fetch_redirect_response=False)
        self.assertEqual(Review.objects.count(), 1)

    # --- photos & videos -----------------------------------------------------------
    def test_photo_is_reencoded_and_metadata_stripped(self):
        buy(self.user, self.product)
        self.client.force_login(self.user)
        upload = SimpleUploadedFile("holiday.jpg", jpeg_bytes(), content_type="image/jpeg")
        self.assertTrue(self.post({}, files=[upload]).json()["ok"])
        item = ReviewMedia.objects.get()
        self.assertEqual(item.kind, "image")
        self.assertTrue(item.file.name.endswith(".webp"))
        self.assertNotIn("holiday", item.file.name)  # random file names
        self.assertTrue(item.thumbnail)
        with Image.open(item.file.path) as img:
            self.assertEqual(img.format, "WEBP")
            self.assertFalse(img.getexif())

    def test_disguised_or_broken_files_are_rejected(self):
        buy(self.user, self.product)
        self.client.force_login(self.user)
        fake = SimpleUploadedFile("photo.jpg", b"<?php echo 'hi'; ?>", content_type="image/jpeg")
        response = self.post({}, files=[fake])
        self.assertEqual(response.status_code, 400)
        self.assertIn("media", response.json()["errors"])
        truncated = SimpleUploadedFile("cut.jpg", jpeg_bytes()[:400], content_type="image/jpeg")
        self.assertEqual(self.post({}, files=[truncated]).status_code, 400)
        mismatch = SimpleUploadedFile("clip.mp4", jpeg_bytes(), content_type="video/mp4")
        self.assertEqual(self.post({}, files=[mismatch]).status_code, 400)
        tiny = SimpleUploadedFile("tiny.png", self._png((50, 50)), content_type="image/png")
        self.assertEqual(self.post({}, files=[tiny]).status_code, 400)
        self.assertFalse(Review.objects.exists())

    def _png(self, size):
        out = io.BytesIO()
        Image.new("RGB", size, "white").save(out, "PNG")
        return out.getvalue()

    def test_file_count_and_single_video_limits(self):
        buy(self.user, self.product)
        self.client.force_login(self.user)
        photos = [SimpleUploadedFile(f"p{i}.jpg", jpeg_bytes(exif=False), content_type="image/jpeg") for i in range(6)]
        self.assertEqual(self.post({}, files=photos).status_code, 400)
        videos = [SimpleUploadedFile(f"v{i}.mp4", mp4_bytes(10), content_type="video/mp4") for i in range(2)]
        response = self.post({}, files=videos)
        self.assertEqual(response.status_code, 400)
        self.assertIn("one video", response.json()["errors"]["media"][0])

    def test_video_duration_is_checked(self):
        buy(self.user, self.product)
        self.client.force_login(self.user)
        long_clip = SimpleUploadedFile("long.mp4", mp4_bytes(95), content_type="video/mp4")
        response = self.post({}, files=[long_clip])
        self.assertEqual(response.status_code, 400)
        self.assertIn("95 seconds", response.json()["errors"]["media"][0])
        short_clip = SimpleUploadedFile("short.mp4", mp4_bytes(20), content_type="video/mp4")
        self.assertEqual(self.post({}, files=[short_clip]).status_code, 200)
        self.assertEqual(ReviewMedia.objects.get().kind, "video")

    def test_oversized_request_is_refused_before_parsing(self):
        buy(self.user, self.product)
        self.client.force_login(self.user)
        response = self.post({}, CONTENT_LENGTH=str(media_rules.MAX_REQUEST_BYTES + 1))
        self.assertEqual(response.status_code, 413)

    def test_edit_can_remove_media_and_delete_cleans_files(self):
        buy(self.user, self.product)
        self.client.force_login(self.user)
        self.post({}, files=[SimpleUploadedFile("a.jpg", jpeg_bytes(), content_type="image/jpeg")])
        item = ReviewMedia.objects.get()
        storage, name = item.file.storage, item.file.name
        self.assertTrue(storage.exists(name))
        self.post({"remove_media": [item.pk]})
        self.assertFalse(ReviewMedia.objects.exists())
        self.assertFalse(storage.exists(name))

        self.post({}, files=[SimpleUploadedFile("b.jpg", jpeg_bytes(), content_type="image/jpeg")])
        name = ReviewMedia.objects.get().file.name
        response = self.client.post(reverse("reviews:delete", args=[self.product.slug]), **AJAX)
        self.assertTrue(response.json()["ok"])
        self.assertFalse(Review.objects.exists())
        self.assertFalse(storage.exists(name))

    def test_photo_filter_and_gallery(self):
        buy(self.user, self.product)
        self.client.force_login(self.user)
        self.post({}, files=[SimpleUploadedFile("a.jpg", jpeg_bytes(), content_type="image/jpeg")])
        other = get_user_model().objects.create_user(email="o@example.com", password="pw-123456")
        Review.objects.create(product=self.product, user=other, rating=4, body="Text only review, still lovely.")
        listing = reverse("reviews:list", args=[self.product.slug])
        self.assertEqual(len(self.client.get(listing).context["reviews"]), 2)
        self.assertEqual(len(self.client.get(listing, {"media": "1"}).context["reviews"]), 1)
        page = self.client.get(self.product.get_absolute_url())
        self.assertEqual(len(page.context["review_gallery"]), 1)
        self.assertContains(page, "data-lightbox")


class Mp4ParserTests(TestCase):
    def test_reads_duration_and_handles_garbage(self):
        self.assertAlmostEqual(media_rules.mp4_duration(io.BytesIO(mp4_bytes(42))), 42)
        self.assertIsNone(media_rules.mp4_duration(io.BytesIO(b"\x00\x00\x00\x14ftypisom" + b"\xff" * 30)))

    def test_sniffing(self):
        self.assertEqual(media_rules.sniff(jpeg_bytes()[:16]), ("image", "jpeg"))
        self.assertEqual(media_rules.sniff(mp4_bytes(1)[:16]), ("video", "mp4"))
        self.assertEqual(media_rules.sniff(b"GIF89a........"), (None, None))
