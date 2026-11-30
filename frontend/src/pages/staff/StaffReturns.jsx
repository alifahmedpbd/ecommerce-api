
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getStaffReturns } from "../../services/returnService";
import { RefreshCw, Eye, RotateCcw } from "lucide-react";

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

export default function StaffReturns() {
  const [returns, setReturns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("all");

  const loadReturns = async () => {
    try {
      setLoading(true);
      setError("");

      const data = await getStaffReturns();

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
        "Unable to load return requests."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReturns();
  }, []);

  const filteredReturns =
    filter === "all"
      ? returns
      : returns.filter((item) => item.status === filter);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <RefreshCw className="animate-spin text-emerald-700" size={30} />
        <span className="ml-3">Loading return requests...</span>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-stone-50">
      <div className="max-w-7xl mx-auto px-4 py-10">

        <div className="flex flex-wrap justify-between items-center gap-4 mb-7">
          <div>
            <h1 className="text-3xl font-bold text-gray-800 flex items-center gap-2">
              <RotateCcw className="text-emerald-700" />
              Return Management
            </h1>

            <p className="text-gray-500 mt-1">
              Manage customer return and exchange requests.
            </p>
          </div>

          <button
            type="button"
            onClick={loadReturns}
            disabled={loading}
            className="bg-gray-800 text-white px-5 py-2 rounded-lg hover:bg-gray-700 disabled:opacity-50 flex items-center gap-2"
          >
            <RefreshCw size={17} />
            Refresh
          </button>
        </div>

        {error && (
          <div className="bg-red-100 text-red-700 p-4 rounded-lg mb-5">
            {error}
            <button
              onClick={loadReturns}
              className="block mt-2 underline font-semibold"
            >
              Try Again
            </button>
          </div>
        )}

        {!error && (
          <>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-6">
              <div className="bg-white border rounded-xl p-4">
                <p className="text-sm text-gray-500">Total Requests</p>
                <p className="text-2xl font-bold">{returns.length}</p>
              </div>

              <div className="bg-white border rounded-xl p-4">
                <p className="text-sm text-gray-500">Requested</p>
                <p className="text-2xl font-bold text-yellow-700">
                  {returns.filter((item) => item.status === "requested").length}
                </p>
              </div>

              <div className="bg-white border rounded-xl p-4">
                <p className="text-sm text-gray-500">Processing</p>
                <p className="text-2xl font-bold text-cyan-700">
                  {returns.filter((item) => item.status === "processing").length}
                </p>
              </div>

              <div className="bg-white border rounded-xl p-4">
                <p className="text-sm text-gray-500">Completed</p>
                <p className="text-2xl font-bold text-emerald-700">
                  {returns.filter((item) => item.status === "completed").length}
                </p>
              </div>
            </div>

            <div className="bg-white border rounded-xl p-4 mb-6">
              <label className="font-semibold mr-3">
                Filter by Status:
              </label>

              <select
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
                className="border rounded-lg px-4 py-2"
              >
                <option value="all">All Requests</option>
                <option value="requested">Requested</option>
                <option value="return_shipped">Return Shipped</option>
                <option value="received">Received</option>
                <option value="inspecting">Inspecting</option>
                <option value="approved">Approved</option>
                <option value="rejected">Rejected</option>
                <option value="processing">Processing</option>
                <option value="completed">Completed</option>
                <option value="cancelled">Cancelled</option>
              </select>
            </div>

            <div className="bg-white border rounded-xl overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="bg-gray-100">
                  <tr>
                    <th className="p-4">Request ID</th>
                    <th className="p-4">Order ID</th>
                    <th className="p-4">Product</th>
                    <th className="p-4">Customer</th>
                    <th className="p-4">Type</th>
                    <th className="p-4">Quantity</th>
                    <th className="p-4">Status</th>
                    <th className="p-4">Action</th>
                  </tr>
                </thead>

                <tbody>
                  {filteredReturns.map((item) => (
                    <tr
                      key={item.id}
                      className="border-t hover:bg-gray-50"
                    >
                      <td className="p-4 font-semibold">
                        #{item.id}
                      </td>

                      <td className="p-4">
                        #{item.order_id}
                      </td>

                      <td className="p-4 font-medium">
                        {item.product?.name || "N/A"}
                      </td>

                      <td className="p-4">
                        {item.customer_name || "N/A"}
                        <div className="text-gray-500 text-xs">
                          {item.customer_email}
                        </div>
                      </td>

                      <td className="p-4 capitalize">
                        {item.request_type}
                      </td>

                      <td className="p-4">
                        {item.quantity}
                      </td>

                      <td className="p-4">
                        <span
                          className={`px-3 py-1 rounded-full capitalize text-xs font-semibold ${
                            statusColors[item.status] ||
                            "bg-gray-100 text-gray-700"
                          }`}
                        >
                          {item.status?.replaceAll("_", " ")}
                        </span>
                      </td>

                      <td className="p-4">
                        <Link
                          to={`/staff/returns/${item.id}`}
                          className="bg-blue-600 text-white px-3 py-2 rounded-lg inline-flex items-center gap-1 hover:bg-blue-700"
                        >
                          <Eye size={15} />
                          Details
                        </Link>
                      </td>
                    </tr>
                  ))}

                  {filteredReturns.length === 0 && (
                    <tr>
                      <td
                        colSpan="8"
                        className="text-center p-8 text-gray-500"
                      >
                        No return requests found.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </>
        )}

      </div>
    </div>
  );
}
