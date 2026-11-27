
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import api from "../../services/api";
import {
  ArrowLeft,
  Package,
  UserRound,
  Save,
  XCircle,
  MessageSquare,
  Trash2,
  Pencil,
  Truck,
} from "lucide-react";

const courierOptions = [
  { value: "pathao", label: "Pathao" },
  { value: "steadfast", label: "Steadfast" },
  { value: "redx", label: "RedX" },
  { value: "sundarban", label: "Sundarban" },
  { value: "ecourier", label: "eCourier" },
];

export default function StaffOrderDetails() {
  const { id } = useParams();
  const navigate = useNavigate();

  const isAdmin = window.location.pathname.startsWith("/admin/orders");

  const [order, setOrder] = useState(null);
  const [newStatus, setNewStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const [courier, setCourier] = useState("");
  const [courierTracking, setCourierTracking] = useState("");
  const [courierEditing, setCourierEditing] = useState(false);

  const [comments, setComments] = useState([]);
  const [newComment, setNewComment] = useState("");
  const [commentSaving, setCommentSaving] = useState(false);
  const [editingComment, setEditingComment] = useState(null);

  // Success message দেখিয়ে পেজ উপরে নিয়ে যাবে
  const showSuccess = (text) => {
    setMessage(text);
    setError("");

    window.scrollTo({
      top: 0,
      behavior: "smooth",
    });
  };

  const fetchOrder = async () => {
    try {
      const response = await api.get(`/staff/orders/${id}/`);

      setOrder(response.data);
      setNewStatus(response.data.status);
      setCourier(response.data.courier || "");
      setCourierTracking(
        response.data.courier_tracking_number || ""
      );
    } catch (err) {
      setError(
        err.response?.data?.error ||
        "Unable to load order details."
      );
    } finally {
      setLoading(false);
    }
  };

  const fetchComments = async () => {
    try {
      const response = await api.get(
        `/staff/orders/${id}/comments/`
      );

      setComments(response.data);
    } catch (err) {
      setError(
        err.response?.data?.error ||
        "Unable to load internal comments."
      );
    }
  };

  useEffect(() => {
    fetchOrder();
    fetchComments();
  }, [id]);

  // Update Order Status
  const saveChanges = async () => {
    try {
      setSaving(true);
      setError("");
      setMessage("");

      await api.patch(`/staff/orders/${id}/status/`, {
        status: newStatus,
      });

      setOrder((prev) => ({
        ...prev,
        status: newStatus,
      }));

      showSuccess("Order status updated successfully.");
    } catch (err) {
      setError(
        err.response?.data?.error ||
        "Unable to update order."
      );
      window.scrollTo({ top: 0, behavior: "smooth" });
    } finally {
      setSaving(false);
    }
  };

  // Cancel Order
  const cancelOrder = async () => {
    const confirmed = window.confirm(
      `Are you sure you want to cancel Order #${id}?`
    );

    if (!confirmed) return;

    try {
      setSaving(true);
      setError("");
      setMessage("");

      await api.patch(`/staff/orders/${id}/status/`, {
        status: "cancelled",
      });

      setOrder((prev) => ({
        ...prev,
        status: "cancelled",
      }));

      setNewStatus("cancelled");

      showSuccess("Order cancelled successfully.");
    } catch (err) {
      setError(
        err.response?.data?.error ||
        "Unable to cancel order."
      );
      window.scrollTo({ top: 0, behavior: "smooth" });
    } finally {
      setSaving(false);
    }
  };

  // Save Courier
  const saveCourier = async () => {
    try {
      setSaving(true);
      setError("");
      setMessage("");

      const response = await api.patch(
        `/admin/orders/${id}/courier/`,
        {
          courier,
          courier_tracking_number: courierTracking,
        }
      );

      setOrder((prev) => ({
        ...prev,
        courier: response.data.courier,
        courier_tracking_number:
          response.data.courier_tracking_number,
      }));

      setCourierEditing(false);

      showSuccess("Courier information saved successfully.");
    } catch (err) {
      setError(
        err.response?.data?.error ||
        "Unable to update courier information."
      );
      window.scrollTo({ top: 0, behavior: "smooth" });
    } finally {
      setSaving(false);
    }
  };

  // Add or Edit Comment
  const submitComment = async () => {
    if (!newComment.trim()) return;

    try {
      setCommentSaving(true);
      setError("");
      setMessage("");

      if (editingComment) {
        await api.patch(
          `/staff/order-comments/${editingComment.id}/`,
          { body: newComment }
        );
      } else {
        await api.post(
          `/staff/orders/${id}/comments/`,
          { body: newComment }
        );
      }

      setNewComment("");
      setEditingComment(null);

      await fetchComments();

      showSuccess(
        editingComment
          ? "Comment updated successfully."
          : "Comment added successfully."
      );
    } catch (err) {
      setError(
        err.response?.data?.error ||
        "Unable to save comment."
      );
      window.scrollTo({ top: 0, behavior: "smooth" });
    } finally {
      setCommentSaving(false);
    }
  };

  // Delete Comment
  const deleteComment = async (commentId) => {
    if (!window.confirm("Delete this comment?")) return;

    try {
      setError("");
      setMessage("");

      await api.delete(
        `/staff/order-comments/${commentId}/`
      );

      await fetchComments();

      showSuccess("Comment deleted successfully.");
    } catch (err) {
      setError(
        err.response?.data?.error ||
        "Unable to delete comment."
      );
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  };

  if (loading) {
    return (
      <div className="p-10 text-center">
        Loading order...
      </div>
    );
  }

  if (!order) {
    return (
      <div className="p-10 text-center text-red-600">
        {error || "Order not found."}
      </div>
    );
  }

  const formatMoney = (value) =>
    `${order.currency?.toUpperCase() || "BDT"} ${Number(
      value || 0
    ).toFixed(2)}`;

  const terminalStatus = [
    "cancelled",
    "delivered",
    "failed",
  ].includes(order.status);

  return (
    <div className="min-h-screen bg-[#FAFAF9] p-5 lg:p-8">
      <div className="max-w-7xl mx-auto">

        {/* Back Button */}
        <button
          onClick={() =>
            navigate(
              isAdmin ? "/admin/orders" : "/staff/orders"
            )
          }
          className="flex items-center gap-2 text-gray-600 hover:text-[#047857] mb-6"
        >
          <ArrowLeft size={18} />
          Back to Orders
        </button>

        {/* Page Heading */}
        <div className="flex flex-wrap justify-between items-center gap-3 mb-6">
          <div>
            <h1 className="text-2xl font-bold text-[#171717]">
              Order #{order.id}
            </h1>

            <p className="text-sm text-gray-500 mt-1">
              {new Date(order.created_at).toLocaleString()}
            </p>
          </div>

          <span className="bg-emerald-100 text-emerald-800 px-4 py-2 rounded-full text-sm font-semibold capitalize">
            {order.status}
          </span>
        </div>

        {/* Success Message */}
        {message && (
          <div className="mb-5 p-4 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 font-medium">
            {message}
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="mb-5 p-4 rounded-lg bg-red-50 border border-red-200 text-red-600 font-medium">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">

          <div className="lg:col-span-2 space-y-5">

            {/* Customer Information */}
            <section className="bg-white rounded-xl shadow-sm overflow-hidden">
              <div className="bg-[#171717] text-white p-4 font-semibold flex items-center gap-2">
                <UserRound size={18} />
                Customer Information
              </div>

              <div className="p-5 space-y-4">
                <div>
                  <p className="text-sm text-gray-500">
                    Customer Name
                  </p>
                  <p className="font-medium mt-1">
                    {order.customer_name}
                  </p>
                </div>

                <div>
                  <p className="text-sm text-gray-500">
                    Customer Email
                  </p>
                  <p className="font-medium mt-1">
                    {order.customer_email}
                  </p>
                </div>

                <div>
                  <p className="text-sm text-gray-500">
                    Phone
                  </p>
                  <p className="font-medium mt-1">
                    {order.customer_phone}
                  </p>
                </div>

                <div>
                  <p className="text-sm text-gray-500">
                    Shipping Address
                  </p>
                  <p className="font-medium mt-1">
                    {order.shipping_address}
                  </p>
                </div>

                {order.stripe_checkout_id && (
                  <div className="border-t pt-4">
                    <p className="text-sm text-gray-500">
                      Stripe Checkout ID
                    </p>
                    <p className="text-sm break-all mt-1">
                      {order.stripe_checkout_id}
                    </p>
                  </div>
                )}
              </div>
            </section>

            {/* Courier Information */}
            <section className="bg-white rounded-xl shadow-sm overflow-hidden">
              <div className="bg-[#171717] text-white p-4 font-semibold flex items-center gap-2">
                <Truck size={18} />
                Courier Information
              </div>

              <div className="p-5 space-y-4">

                <div>
                  <p className="text-sm text-gray-500">
                    Courier
                  </p>

                  {isAdmin && courierEditing ? (
                    <select
                      value={courier}
                      onChange={(e) =>
                        setCourier(e.target.value)
                      }
                      className="w-full border rounded-lg p-3 mt-2"
                    >
                      <option value="">Not Assigned</option>

                      {courierOptions.map((item) => (
                        <option
                          key={item.value}
                          value={item.value}
                        >
                          {item.label}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <p className="font-medium mt-1">
                      {courierOptions.find(
                        (item) => item.value === order.courier
                      )?.label || "Not Assigned"}
                    </p>
                  )}
                </div>

                <div>
                  <p className="text-sm text-gray-500">
                    Courier Tracking Number
                  </p>

                  {isAdmin && courierEditing ? (
                    <input
                      value={courierTracking}
                      onChange={(e) =>
                        setCourierTracking(e.target.value)
                      }
                      placeholder="Enter courier tracking number"
                      className="w-full border rounded-lg p-3 mt-2"
                    />
                  ) : (
                    <p className="font-medium mt-1">
                      {order.courier_tracking_number ||
                        "Not Assigned"}
                    </p>
                  )}
                </div>

                {isAdmin && (
                  <div>
                    {courierEditing ? (
                      <div className="flex gap-3">
                        <button
                          onClick={saveCourier}
                          disabled={saving}
                          className="flex-1 bg-[#047857] text-white rounded-lg py-3 font-semibold disabled:opacity-50"
                        >
                          {saving
                            ? "Saving..."
                            : "Save Courier"}
                        </button>

                        <button
                          onClick={() => {
                            setCourier(order.courier || "");
                            setCourierTracking(
                              order.courier_tracking_number || ""
                            );
                            setCourierEditing(false);
                          }}
                          disabled={saving}
                          className="px-5 bg-gray-100 rounded-lg"
                        >
                          Cancel
                        </button>
                      </div>
                    ) : (
                      <button
                        onClick={() =>
                          setCourierEditing(true)
                        }
                        className="w-full bg-gray-100 text-[#171717] rounded-lg py-3 font-semibold hover:bg-gray-200"
                      >
                        Edit Courier
                      </button>
                    )}
                  </div>
                )}

              </div>
            </section>

            {/* Ordered Products */}
            <section className="bg-white rounded-xl shadow-sm overflow-hidden">
              <div className="bg-[#047857] text-white p-4 font-semibold flex items-center gap-2">
                <Package size={18} />
                Ordered Products
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="p-4">Product</th>
                      <th className="p-4">Price</th>
                      <th className="p-4">Qty</th>
                      <th className="p-4">Subtotal</th>
                    </tr>
                  </thead>

                  <tbody>
                    {order.items?.map((item) => (
                      <tr key={item.id} className="border-t">
                        <td className="p-4 font-medium">
                          {item.product?.name}
                        </td>

                        <td className="p-4">
                          {formatMoney(item.product?.price)}
                        </td>

                        <td className="p-4">
                          {item.quantity}
                        </td>

                        <td className="p-4 font-semibold">
                          {formatMoney(
                            Number(item.product?.price || 0) *
                            item.quantity
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            {/* Internal Comments */}
            <section className="bg-white rounded-xl shadow-sm overflow-hidden">
              <div className="bg-[#171717] text-white p-4 font-semibold flex items-center gap-2">
                <MessageSquare size={18} />
                Internal Comments
              </div>

              <div className="p-5 space-y-4">
                <textarea
                  value={newComment}
                  onChange={(e) =>
                    setNewComment(e.target.value)
                  }
                  rows={3}
                  placeholder="Write an internal comment..."
                  className="w-full border rounded-lg p-3 outline-none focus:ring-2 focus:ring-emerald-500"
                />

                <button
                  onClick={submitComment}
                  disabled={
                    commentSaving || !newComment.trim()
                  }
                  className="bg-[#047857] text-white px-5 py-2.5 rounded-lg font-semibold disabled:opacity-50"
                >
                  {commentSaving
                    ? "Saving..."
                    : editingComment
                    ? "Update Comment"
                    : "Add Comment"}
                </button>

                {editingComment && (
                  <button
                    onClick={() => {
                      setEditingComment(null);
                      setNewComment("");
                    }}
                    className="ml-3 text-gray-500"
                  >
                    Cancel Edit
                  </button>
                )}

                <div className="border-t pt-4 space-y-4">
                  {comments.length === 0 ? (
                    <p className="text-sm text-gray-500">
                      No internal comments yet.
                    </p>
                  ) : (
                    comments.map((comment) => (
                      <div
                        key={comment.id}
                        className="bg-stone-50 rounded-lg p-4"
                      >
                        <div className="flex flex-wrap justify-between gap-2">
                          <strong className="text-sm">
                            {comment.author_name}
                          </strong>

                          <span className="text-xs text-gray-500">
                            {new Date(
                              comment.created_at
                            ).toLocaleString()}
                          </span>
                        </div>

                        <p className="text-sm mt-2 whitespace-pre-wrap">
                          {comment.body}
                        </p>

                        {isAdmin && (
                          <div className="flex gap-3 mt-3">
                            <button
                              onClick={() => {
                                setEditingComment(comment);
                                setNewComment(comment.body);
                              }}
                              className="text-sm text-emerald-700 flex items-center gap-1"
                            >
                              <Pencil size={14} />
                              Edit
                            </button>

                            <button
                              onClick={() =>
                                deleteComment(comment.id)
                              }
                              className="text-sm text-red-600 flex items-center gap-1"
                            >
                              <Trash2 size={14} />
                              Delete
                            </button>
                          </div>
                        )}
                      </div>
                    ))
                  )}
                </div>
              </div>
            </section>

          </div>

          {/* Order Summary */}
          <aside>
            <section className="bg-white rounded-xl shadow-sm overflow-hidden">
              <div className="bg-[#047857] text-white p-4 font-semibold">
                Order Summary
              </div>

              <div className="p-5 space-y-4">

                <div className="flex justify-between text-sm">
                  <span className="text-gray-500">
                    Order Total
                  </span>
                  <strong>{formatMoney(order.amount)}</strong>
                </div>

                <div className="border-t pt-4">
                  <label className="text-sm font-semibold block mb-2">
                    Order Status
                  </label>

                  <select
                    value={newStatus}
                    onChange={(e) =>
                      setNewStatus(e.target.value)
                    }
                    disabled={saving || terminalStatus}
                    className="w-full border rounded-lg p-3 text-sm outline-none focus:ring-2 focus:ring-emerald-500 disabled:opacity-60"
                  >
                    <option value="pending">Pending</option>
                    <option value="processing">Processing</option>
                    <option value="shipped">Shipped</option>
                    <option value="delivered">Delivered</option>
                    <option value="cancelled">Cancelled</option>
                    <option value="failed">Failed</option>
                  </select>
                </div>

                <button
                  onClick={saveChanges}
                  disabled={
                    saving ||
                    newStatus === order.status ||
                    terminalStatus
                  }
                  className="w-full bg-[#047857] text-white rounded-lg py-3 flex items-center justify-center gap-2 font-semibold hover:bg-emerald-800 disabled:opacity-50"
                >
                  <Save size={17} />
                  {saving ? "Saving..." : "Save Changes"}
                </button>

                {order.status === "pending" && (
                  <button
                    onClick={cancelOrder}
                    disabled={saving}
                    className="w-full bg-red-50 text-red-600 rounded-lg py-3 flex items-center justify-center gap-2 font-semibold hover:bg-red-100 disabled:opacity-50"
                  >
                    <XCircle size={17} />
                    Cancel Order
                  </button>
                )}

              </div>
            </section>
          </aside>

        </div>
      </div>
    </div>
  );
}
