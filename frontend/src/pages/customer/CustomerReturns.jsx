
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  getCustomerReturns,
  cancelReturnRequest,
} from "../../services/returnService";

const statusColors = {
  requested: "bg-yellow-100 text-yellow-800",
  return_shipped: "bg-blue-100 text-blue-800",
  received: "bg-indigo-100 text-indigo-800",
  inspecting: "bg-purple-100 text-purple-800",
  approved: "bg-green-100 text-green-800",
  rejected: "bg-red-100 text-red-800",
  processing: "bg-cyan-100 text-cyan-800",
  completed: "bg-emerald-100 text-emerald-800",
  cancelled: "bg-gray-200 text-gray-700",
};

export default function CustomerReturns() {
  const [returns, setReturns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [cancellingId, setCancellingId] = useState(null);

  const loadReturns = async () => {
    try {
      setLoading(true);
      setError("");

      const data = await getCustomerReturns();

      setReturns(
        Array.isArray(data)
          ? data
          : Array.isArray(data.results)
            ? data.results
            : []
      );
    } catch (err) {
      setError(
        err.response?.data?.error ||
        err.response?.data?.detail ||
        "Failed to load return requests."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReturns();
  }, []);

  const handleCancel = async (id) => {
    const confirmed = window.confirm(
      "Are you sure you want to cancel this request?"
    );

    if (!confirmed) return;

    try {
      setCancellingId(id);
      setError("");
      setMessage("");

      await cancelReturnRequest(id);

      setMessage("Request cancelled successfully.");
      await loadReturns();
    } catch (err) {
      setError(
        err.response?.data?.error ||
        err.response?.data?.detail ||
        "Unable to cancel request."
      );
    } finally {
      setCancellingId(null);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        Loading return requests...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-stone-50">
      <div className="max-w-6xl mx-auto px-4 py-10">

        <div className="flex flex-wrap justify-between items-center gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-bold text-gray-800">
              My Return & Exchange Requests
            </h1>

            <p className="text-gray-500 mt-2">
              Track your refund and exchange requests.
            </p>
          </div>

          <Link
            to="/dashboard"
            className="bg-gray-800 text-white px-5 py-2 rounded-lg hover:bg-gray-700"
          >
            My Dashboard
          </Link>
        </div>

        {message && (
          <div className="bg-green-100 text-green-800 p-3 rounded-lg mb-4">
            {message}
          </div>
        )}

        {error && (
          <div className="bg-red-100 text-red-700 p-3 rounded-lg mb-4">
            {error}
          </div>
        )}

        {returns.length === 0 ? (
          <div className="bg-white border rounded-xl p-10 text-center">
            <h2 className="text-xl font-semibold">
              No Return Requests Found
            </h2>

            <p className="text-gray-500 mt-2">
              You have not submitted any return or exchange requests yet.
            </p>

            <Link
              to="/dashboard"
              className="inline-block mt-5 bg-emerald-700 text-white px-5 py-2 rounded-lg"
            >
              Go to Dashboard
            </Link>
          </div>
        ) : (
          <div className="grid gap-5">
            {returns.map((item) => (
              <div
                key={item.id}
                className="bg-white border rounded-xl shadow-sm p-5"
              >
                <div className="flex flex-wrap justify-between gap-3">

                  <div>
                    <h2 className="text-lg font-bold text-gray-800">
                      {item.product?.name || "Product"}
                    </h2>

                    <p className="text-sm text-gray-500 mt-1">
                      Request ID: #{item.id}
                    </p>

                    <p className="text-sm text-gray-500">
                      Order ID: #{item.order_id}
                    </p>
                  </div>

                  <span
                    className={`h-fit px-3 py-1 rounded-full text-sm font-semibold capitalize ${
                      statusColors[item.status] ||
                      "bg-gray-100 text-gray-700"
                    }`}
                  >
                    {item.status?.replaceAll("_", " ")}
                  </span>
                </div>

                <div className="grid sm:grid-cols-3 gap-4 mt-5">
                  <div>
                    <p className="text-xs text-gray-500">
                      Request Type
                    </p>

                    <p className="font-semibold capitalize">
                      {item.request_type}
                    </p>
                  </div>

                  <div>
                    <p className="text-xs text-gray-500">
                      Quantity
                    </p>

                    <p className="font-semibold">
                      {item.quantity}
                    </p>
                  </div>

                  <div>
                    <p className="text-xs text-gray-500">
                      Submitted
                    </p>

                    <p className="font-semibold">
                      {item.created_at
                        ? new Date(item.created_at).toLocaleDateString()
                        : "N/A"}
                    </p>
                  </div>
                </div>

                <div className="mt-4">
                  <p className="text-xs text-gray-500">
                    Reason
                  </p>

                  <p className="text-gray-700">
                    {item.reason || "N/A"}
                  </p>
                </div>

                {item.product_image && (
                  <div className="mt-4">
                    <p className="text-xs text-gray-500 mb-2">
                      Uploaded Product Image
                    </p>

                    <img
                      src={item.product_image}
                      alt="Return product"
                      className="w-28 h-28 object-cover rounded-lg border"
                    />
                  </div>
                )}

                {item.rejection_reason && (
                  <div className="mt-4 bg-red-50 p-3 rounded-lg">
                    <p className="font-semibold text-red-700">
                      Rejection Reason
                    </p>

                    <p className="text-red-600">
                      {item.rejection_reason}
                    </p>
                  </div>
                )}

                {item.refund_amount && (
                  <p className="mt-3 font-semibold">
                    Refund Amount: ৳{item.refund_amount}
                  </p>
                )}

                {item.refund_method && (
                  <p className="mt-2 text-sm">
                    Refund Method: {item.refund_method.replaceAll("_", " ")}
                  </p>
                )}

                {item.return_tracking_number && (
                  <p className="mt-3 text-sm">
                    Return Tracking: {item.return_courier} -{" "}
                    {item.return_tracking_number}
                  </p>
                )}

                {item.replacement_tracking_number && (
                  <p className="mt-2 text-sm">
                    Replacement Tracking: {item.replacement_courier} -{" "}
                    {item.replacement_tracking_number}
                  </p>
                )}

                {item.status === "requested" && (
                  <button
                    type="button"
                    onClick={() => handleCancel(item.id)}
                    disabled={cancellingId === item.id}
                    className="mt-5 bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700 disabled:opacity-50"
                  >
                    {cancellingId === item.id
                      ? "Cancelling..."
                      : "Cancel Request"}
                  </button>
                )}
              </div>
            ))}
          </div>
        )}

      </div>
    </div>
  );
}
