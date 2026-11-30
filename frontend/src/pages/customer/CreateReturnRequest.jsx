
import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { ArrowLeft, Package, LoaderCircle } from "lucide-react";
import { createReturnRequest } from "../../services/returnService";

export default function CreateReturnRequest() {
  const navigate = useNavigate();
  const location = useLocation();

  const orderInfo = location.state || {};

  const [form, setForm] = useState({
    order_item: orderInfo.orderItemId || "",
    request_type: "refund",
    quantity: 1,
    reason: "",
    product_image: null,
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleChange = (e) => {
    const { name, value, files } = e.target;

    setForm((prev) => ({
      ...prev,
      [name]: files ? files[0] : value,
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (!form.order_item || !form.reason.trim()) {
      setError("Order item ID and reason are required.");
      return;
    }

    if (
      !Number.isInteger(Number(form.quantity)) ||
      Number(form.quantity) < 1
    ) {
      setError("Please enter a valid quantity.");
      return;
    }

    if (
      orderInfo.quantity &&
      Number(form.quantity) > Number(orderInfo.quantity)
    ) {
      setError(`You can request maximum ${orderInfo.quantity} item(s).`);
      return;
    }

    const formData = new FormData();

    formData.append("order_item", form.order_item);
    formData.append("request_type", form.request_type);
    formData.append("quantity", form.quantity);
    formData.append("reason", form.reason.trim());

    if (form.product_image) {
      formData.append("product_image", form.product_image);
    }

    try {
      setLoading(true);

      await createReturnRequest(formData);

      alert("Return / Exchange request submitted successfully!");
      navigate("/my-returns");
    } catch (err) {
      const data = err.response?.data;

      const message =
        data?.error ||
        data?.detail ||
        data?.non_field_errors?.[0] ||
        data?.order_item?.[0] ||
        data?.quantity?.[0] ||
        data?.request_type?.[0] ||
        "Failed to submit request.";

      setError(
        typeof message === "string"
          ? message
          : "Failed to submit request."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-stone-50 px-4 py-10">
      <div className="max-w-2xl mx-auto">

        <button
          type="button"
          onClick={() => navigate(-1)}
          className="inline-flex items-center gap-2 text-stone-600 hover:text-emerald-700 mb-5"
        >
          <ArrowLeft size={18} />
          Go Back
        </button>

        <div className="bg-white border border-stone-200 rounded-2xl shadow-sm p-6 sm:p-8">

          <div className="flex items-center gap-3 mb-2">
            <div className="bg-emerald-50 text-emerald-700 p-3 rounded-xl">
              <Package size={24} />
            </div>

            <h1 className="text-2xl font-bold text-gray-800">
              Return / Exchange Request
            </h1>
          </div>

          <p className="text-gray-500 mb-6">
            Submit a request for a delivered order item.
          </p>

          {orderInfo.orderId && (
            <div className="bg-emerald-50 border border-emerald-100 rounded-xl p-4 mb-6">
              <p className="text-sm text-emerald-800">
                Order #{orderInfo.orderId}
              </p>

              <p className="font-semibold text-emerald-900 mt-1">
                {orderInfo.productName || "Selected Product"}
              </p>

              <p className="text-sm text-emerald-700 mt-1">
                Available quantity: {orderInfo.quantity}
              </p>
            </div>
          )}

          {error && (
            <div className="bg-red-100 text-red-700 p-3 rounded-lg mb-5">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">

            {!orderInfo.orderItemId && (
              <div>
                <label className="block font-medium mb-2">
                  Order Item ID
                </label>

                <input
                  type="number"
                  name="order_item"
                  value={form.order_item}
                  onChange={handleChange}
                  min="1"
                  required
                  className="w-full border rounded-lg px-4 py-3"
                  placeholder="Enter Order Item ID"
                />
              </div>
            )}

            <div>
              <label className="block font-medium mb-2">
                Request Type
              </label>

              <select
                name="request_type"
                value={form.request_type}
                onChange={handleChange}
                className="w-full border rounded-lg px-4 py-3"
              >
                <option value="refund">Refund</option>
                <option value="exchange">Exchange</option>
              </select>
            </div>

            <div>
              <label className="block font-medium mb-2">
                Quantity
              </label>

              <input
                type="number"
                name="quantity"
                value={form.quantity}
                onChange={handleChange}
                onBlur={() => {
                  if (Number(form.quantity) < 1) {
                    setForm((prev) => ({ ...prev, quantity: 1 }));
                  }
                }}
                min="1"
                max={orderInfo.quantity || undefined}
                required
                className="w-full border rounded-lg px-4 py-3"
              />
            </div>

            <div>
              <label className="block font-medium mb-2">
                Reason
              </label>

              <textarea
                name="reason"
                value={form.reason}
                onChange={handleChange}
                required
                rows="4"
                className="w-full border rounded-lg px-4 py-3"
                placeholder="Explain why you want to return or exchange this product..."
              />
            </div>

            <div>
              <label className="block font-medium mb-2">
                Product Image (Optional)
              </label>

              <input
                type="file"
                name="product_image"
                onChange={handleChange}
                accept="image/*"
                className="w-full border rounded-lg px-4 py-3"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full flex items-center justify-center gap-2 bg-emerald-700 text-white py-3 rounded-lg font-semibold hover:bg-emerald-800 disabled:opacity-50"
            >
              {loading ? (
                <>
                  <LoaderCircle size={20} className="animate-spin" />
                  Submitting...
                </>
              ) : (
                "Submit Request"
              )}
            </button>

          </form>
        </div>
      </div>
    </div>
  );
}
