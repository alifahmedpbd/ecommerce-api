
import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import api from "../../services/api";
import {
  updateReturnShipping,
  receiveReturn,
  inspectReturn,
  decideReturn,
} from "../../services/returnService";

export default function StaffReturnDetails() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [item, setItem] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const [shipping, setShipping] = useState({
    return_courier: "",
    return_tracking_number: "",
  });

  const [inspectionNotes, setInspectionNotes] = useState("");
  const [rejectionReason, setRejectionReason] = useState("");

  const loadDetails = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await api.get("/staff/returns/");
      const data = Array.isArray(response.data)
        ? response.data
        : response.data.results || [];

      const found = data.find(
        (returnItem) => String(returnItem.id) === String(id)
      );

      if (!found) {
        setError("Return request not found.");
      } else {
        setItem(found);
        setShipping({
          return_courier: found.return_courier || "",
          return_tracking_number:
            found.return_tracking_number || "",
        });
        setInspectionNotes(found.inspection_notes || "");
        setRejectionReason(found.rejection_reason || "");
      }
    } catch (err) {
      setError(
        err.response?.data?.error ||
        "Failed to load return details."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDetails();
  }, [id]);

  const runAction = async (action, successMessage) => {
    try {
      setSaving(true);
      setError("");
      setMessage("");

      await action();

      setMessage(successMessage);
      await loadDetails();
    } catch (err) {
      setError(
        err.response?.data?.error ||
        err.response?.data?.detail ||
        "Action failed."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleShipping = (e) => {
    e.preventDefault();

    runAction(
      () => updateReturnShipping(id, shipping),
      "Return shipping information saved."
    );
  };

  const handleReceive = () => {
    if (!window.confirm("Confirm that you received this product?")) {
      return;
    }

    runAction(
      () => receiveReturn(id),
      "Product marked as received."
    );
  };

  const handleInspection = (e) => {
    e.preventDefault();

    runAction(
      () => inspectReturn(id, {
        inspection_notes: inspectionNotes,
      }),
      "Inspection completed."
    );
  };

  const handleDecision = (decision) => {
    if (
      decision === "rejected" &&
      !rejectionReason.trim()
    ) {
      setError("Rejection reason is required.");
      return;
    }

    if (!window.confirm(`Are you sure you want to ${decision}?`)) {
      return;
    }

    runAction(
      () => decideReturn(id, {
        decision,
        rejection_reason: rejectionReason,
      }),
      `Return request ${decision} successfully.`
    );
  };

  if (loading) {
    return <div className="p-10 text-center">Loading...</div>;
  }

  if (!item) {
    return (
      <div className="max-w-4xl mx-auto p-8">
        <p className="text-red-600">{error || "Request not found."}</p>
        <button onClick={() => navigate("/staff/returns")}>
          Back
        </button>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto px-4 py-10">
      <button
        onClick={() => navigate("/staff/returns")}
        className="text-blue-600 mb-5"
      >
        ← Back to Return Requests
      </button>

      <h1 className="text-3xl font-bold mb-6">
        Return Request #{item.id}
      </h1>

      {error && (
        <div className="bg-red-100 text-red-700 p-3 rounded mb-4">
          {error}
        </div>
      )}

      {message && (
        <div className="bg-green-100 text-green-700 p-3 rounded mb-4">
          {message}
        </div>
      )}

      <div className="bg-white border rounded-xl p-6 mb-6">
        <h2 className="text-xl font-bold mb-4">
          Request Information
        </h2>

        <div className="grid sm:grid-cols-2 gap-4">
          <p><b>Order ID:</b> #{item.order_id}</p>
          <p><b>Product:</b> {item.product.name}</p>
          <p><b>Customer:</b> {item.customer_name}</p>
          <p><b>Email:</b> {item.customer_email}</p>
          <p><b>Type:</b> {item.request_type}</p>
          <p><b>Quantity:</b> {item.quantity}</p>
          <p><b>Status:</b> {item.status?.replaceAll("_", " ")}</p>
          <p><b>Created:</b> {item.created_at ? new Date(item.created_at).toLocaleString() : "N/A"}</p>
        </div>

        <div className="mt-4">
          <b>Reason:</b>
          <p className="text-gray-600 mt-1">{item.reason}</p>
        </div>

        {item.product_image && (
          <div className="mt-5">
            <p className="font-semibold mb-2">Customer Image</p>
            <img
              src={item.product_image}
              alt="Returned product"
              className="w-48 h-48 object-cover rounded-lg border"
            />
          </div>
        )}
      </div>

      {(item.status === "requested" ||
        item.status === "return_shipped") && (
        <div className="bg-white border rounded-xl p-6 mb-6">
          <h2 className="text-xl font-bold mb-4">
            Return Shipping
          </h2>

          <form onSubmit={handleShipping} className="space-y-4">
            <input
              value={shipping.return_courier}
              onChange={(e) =>
                setShipping({
                  ...shipping,
                  return_courier: e.target.value,
                })
              }
              placeholder="Courier Name"
              required
              className="w-full border rounded-lg p-3"
            />

            <input
              value={shipping.return_tracking_number}
              onChange={(e) =>
                setShipping({
                  ...shipping,
                  return_tracking_number: e.target.value,
                })
              }
              placeholder="Tracking Number"
              required
              className="w-full border rounded-lg p-3"
            />

            <button
              disabled={saving}
              className="bg-blue-600 text-white px-5 py-2 rounded-lg disabled:opacity-50"
            >
              Save Shipping
            </button>
          </form>
        </div>
      )}

      {(item.status === "requested" ||
        item.status === "return_shipped") && (
        <div className="bg-white border rounded-xl p-6 mb-6">
          <h2 className="text-xl font-bold mb-4">
            Receive Product
          </h2>

          <button
            onClick={handleReceive}
            disabled={saving}
            className="bg-indigo-600 text-white px-5 py-2 rounded-lg disabled:opacity-50"
          >
            Mark as Received
          </button>
        </div>
      )}

      {(item.status === "received" ||
        item.status === "inspecting") && (
        <div className="bg-white border rounded-xl p-6 mb-6">
          <h2 className="text-xl font-bold mb-4">
            Product Inspection
          </h2>

          <form onSubmit={handleInspection} className="space-y-4">
            <textarea
              value={inspectionNotes}
              onChange={(e) => setInspectionNotes(e.target.value)}
              rows="4"
              placeholder="Inspection notes..."
              className="w-full border rounded-lg p-3"
            />

            <button
              disabled={saving}
              className="bg-purple-600 text-white px-5 py-2 rounded-lg disabled:opacity-50"
            >
              Save Inspection
            </button>
          </form>
        </div>
      )}

      {item.status === "inspecting" && (
        <div className="bg-white border rounded-xl p-6">
          <h2 className="text-xl font-bold mb-4">
            Return Decision
          </h2>

          <textarea
            value={rejectionReason}
            onChange={(e) => setRejectionReason(e.target.value)}
            rows="3"
            placeholder="Rejection reason (required only when rejecting)"
            className="w-full border rounded-lg p-3 mb-4"
          />

          <div className="flex flex-wrap gap-3">
            <button
              onClick={() => handleDecision("approved")}
              disabled={saving}
              className="bg-green-600 text-white px-5 py-2 rounded-lg disabled:opacity-50"
            >
              Approve
            </button>

            <button
              onClick={() => handleDecision("rejected")}
              disabled={saving}
              className="bg-red-600 text-white px-5 py-2 rounded-lg disabled:opacity-50"
            >
              Reject
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
