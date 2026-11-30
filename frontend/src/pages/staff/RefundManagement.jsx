
import { useEffect, useState } from "react";
import {
  getRefundRequests,
  processRefund,
  completeRefund,
} from "../../services/returnService";

export default function RefundManagement() {
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [forms, setForms] = useState({});

  const loadRequests = async () => {
    try {
      setLoading(true);
      setError("");

      const data = await getRefundRequests();

      const list = Array.isArray(data)
        ? data
        : data.results || [];

      setRequests(list);

      setForms((previous) => {
        const next = { ...previous };

        list.forEach((item) => {
          if (!next[item.id]) {
            next[item.id] = {
              refund_amount: item.refund_amount || "",
              refund_method: item.refund_method || "original_payment",
              refund_reference: item.refund_reference || "",
            };
          }
        });

        return next;
      });
    } catch (err) {
      setError(
        err.response?.data?.error ||
        "Failed to load refund requests."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRequests();
  }, []);

  const updateForm = (id, field, value) => {
    setForms((prev) => ({
      ...prev,
      [id]: {
        ...prev[id],
        [field]: value,
      },
    }));
  };

  const handleProcess = async (item) => {
    try {
      setError("");
      setMessage("");

      const data = forms[item.id];

      await processRefund(item.id, {
        refund_amount: data.refund_amount,
        refund_method: data.refund_method,
      });

      setMessage(`Refund #${item.id} moved to processing.`);
      await loadRequests();
    } catch (err) {
      setError(
        err.response?.data?.error ||
        "Failed to process refund."
      );
    }
  };

  const handleComplete = async (item) => {
    try {
      setError("");
      setMessage("");

      const data = forms[item.id];

      await completeRefund(item.id, {
        refund_reference: data.refund_reference,
      });

      setMessage(`Refund #${item.id} completed.`);
      await loadRequests();
    } catch (err) {
      setError(
        err.response?.data?.error ||
        "Failed to complete refund."
      );
    }
  };

  if (loading) {
    return <div className="p-10 text-center">Loading refunds...</div>;
  }

  return (
    <div className="max-w-7xl mx-auto px-4 py-10">
      <div className="flex justify-between items-center flex-wrap gap-3 mb-7">
        <div>
          <h1 className="text-3xl font-bold">
            Refund Management
          </h1>
          <p className="text-gray-500 mt-1">
            Process and complete customer refunds.
          </p>
        </div>

        <button
          onClick={loadRequests}
          className="bg-gray-800 text-white px-5 py-2 rounded-lg"
        >
          Refresh
        </button>
      </div>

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

      {requests.length === 0 ? (
        <div className="bg-white border rounded-xl p-10 text-center">
          No refund requests available.
        </div>
      ) : (
        <div className="grid gap-6">
          {requests.map((item) => {
            const form = forms[item.id] || {};

            return (
              <div
                key={item.id}
                className="bg-white border rounded-xl p-6 shadow-sm"
              >
                <div className="flex flex-wrap justify-between gap-3 mb-5">
                  <div>
                    <h2 className="text-xl font-bold">
                      Refund #{item.id}
                    </h2>
                    <p className="text-gray-500">
                      Order #{item.order_id} · {item.product.name}
                    </p>
                  </div>

                  <span className="bg-blue-100 text-blue-800 px-3 py-1 rounded-full h-fit capitalize">
                    {item.status}
                  </span>
                </div>

                <div className="grid sm:grid-cols-3 gap-4 mb-5">
                  <p>
                    <b>Customer:</b>{" "}
                    {item.customer_name || "N/A"}
                  </p>

                  <p>
                    <b>Quantity:</b> {item.quantity}
                  </p>

                  <p>
                    <b>Type:</b> {item.request_type}
                  </p>
                </div>

                {item.status === "approved" && (
                  <div className="border-t pt-5 space-y-4">
                    <h3 className="font-bold">Process Refund</h3>

                    <div className="grid sm:grid-cols-2 gap-4">
                      <input
                        type="number"
                        min="0.01"
                        step="0.01"
                        placeholder="Refund Amount"
                        value={form.refund_amount ?? ""}
                        onChange={(e) =>
                          updateForm(
                            item.id,
                            "refund_amount",
                            e.target.value
                          )
                        }
                        className="border rounded-lg p-3"
                      />

                      <select
                        value={
                          form.refund_method ||
                          "original_payment"
                        }
                        onChange={(e) =>
                          updateForm(
                            item.id,
                            "refund_method",
                            e.target.value
                          )
                        }
                        className="border rounded-lg p-3"
                      >
                        <option value="original_payment">
                          Original Payment Method
                        </option>
                        <option value="bank">
                          Bank Transfer
                        </option>
                        <option value="mobile_banking">
                          Mobile Banking
                        </option>
                        <option value="cash">Cash</option>
                      </select>
                    </div>

                    <button
                      onClick={() => handleProcess(item)}
                      className="bg-blue-600 text-white px-5 py-2 rounded-lg"
                    >
                      Process Refund
                    </button>
                  </div>
                )}

                {item.status === "processing" && (
                  <div className="border-t pt-5 space-y-4">
                    <h3 className="font-bold">Complete Refund</h3>

                    <p>
                      Refund Amount: ৳{item.refund_amount}
                    </p>

                    <p>
                      Refund Method: {item.refund_method}
                    </p>

                    <input
                      type="text"
                      value={form.refund_reference ?? ""}
                      onChange={(e) =>
                        updateForm(
                          item.id,
                          "refund_reference",
                          e.target.value
                        )
                      }
                      placeholder="Transaction / Reference Number"
                      className="w-full border rounded-lg p-3"
                    />

                    <button
                      onClick={() => handleComplete(item)}
                      className="bg-green-600 text-white px-5 py-2 rounded-lg"
                    >
                      Complete Refund
                    </button>
                  </div>
                )}

                {item.status === "completed" && (
                  <p className="text-green-700 font-semibold border-t pt-4">
                    Refund completed.
                  </p>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
