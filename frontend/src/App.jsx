
import { useEffect, useMemo, useState } from "react";

import {
  Activity,
  AlertTriangle,
  BarChart3,
  Building2,
  CheckCircle2,
  Clock3,
  FileCheck,
  LayoutDashboard,
  RefreshCw,
  Search,
  ShieldAlert,
  Menu,
  X,
} from "lucide-react";

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
  ComposedChart,
} from "recharts";

import "./App.css";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

const API_URLS = {
  overview: `${API_BASE}/overview`,
  bottlenecks: `${API_BASE}/bottlenecks`,
  temporal: `${API_BASE}/temporal-trends`,
};

const STATUS_COLORS = [
  "#2563eb",
  "#0d9488",
  "#f59e0b",
  "#8b5cf6",
  "#64748b",
  "#ec4899",
  "#ef4444",
  "#94a3b8",
];

const NAV_ITEMS = [
  {
    id: "dashboard",
    label: "Dashboard",
    icon: LayoutDashboard,
  },
  {
    id: "service-entities",
    label: "Service Entities",
    icon: Building2,
  },
  {
    id: "performance-analytics",
    label: "Performance Analytics",
    icon: BarChart3,
  },
  {
    id: "application-status",
    label: "Application Status",
    icon: FileCheck,
  },
];

const PAGE_TITLES = {
  dashboard: {
    title: "Operations Dashboard",
    subtitle: "Historical overview of application processing and operational performance.",
  },
  "service-entities": {
    title: "Service Entities",
    subtitle: "Explore processing performance across the available service entities.",
  },
  "performance-analytics": {
    title: "Performance Analytics",
    subtitle: "Analyze historical processing trends and service-level patterns.",
  },
  "application-status": {
    title: "Application Status",
    subtitle: "Review the distribution of recorded applications by final status.",
  },
};

function formatNumber(value) {
  return Number(value ?? 0).toLocaleString();
}

function formatDays(value) {
  return Number(value ?? 0).toFixed(1);
}

function getSeverityClass(severity) {
  return String(severity || "").toLowerCase();
}

function EmptyState({ message }) {
  return <div className="empty-state">{message}</div>;
}

function PanelHeader({ title, description, children }) {
  return (
    <div className="panel-header">
      <div>
        <h3>{title}</h3>
        {description && <p>{description}</p>}
      </div>
      {children}
    </div>
  );
}

function App() {
  const [data, setData] = useState(null);
  const [bottleneckData, setBottleneckData] = useState(null);
  const [temporalData, setTemporalData] = useState(null);

  const [activePage, setActivePage] = useState("dashboard");
  const [selectedService, setSelectedService] = useState("");
  const [serviceSearch, setServiceSearch] = useState("");
  const [sortOrder, setSortOrder] = useState("highest");

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  async function fetchData(isRefresh = false) {
    try {
      if (isRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }

      setError("");

      const [overviewResponse, bottleneckResponse, temporalResponse] =
        await Promise.all([
          fetch(API_URLS.overview),
          fetch(API_URLS.bottlenecks),
          fetch(API_URLS.temporal),
        ]);

      if (
        !overviewResponse.ok ||
        !bottleneckResponse.ok ||
        !temporalResponse.ok
      ) {
        throw new Error(
          "Unable to load OpsVision data. Please check the API server."
        );
      }

      const [overview, bottlenecks, temporal] = await Promise.all([
        overviewResponse.json(),
        bottleneckResponse.json(),
        temporalResponse.json(),
      ]);

      setData(overview);
      setBottleneckData(bottlenecks);
      setTemporalData(temporal);

      setSelectedService((current) => {
        if (current && temporal.services.includes(current)) {
          return current;
        }

        return temporal.services[0] || "";
      });
    } catch (err) {
      setError(err.message || "Something went wrong while loading data.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }

  useEffect(() => {
    fetchData();
  }, []);

  const sortedServices = useMemo(() => {
    if (!data?.services) return [];

    return [...data.services].sort((a, b) => {
      if (sortOrder === "highest") {
        return b.median_processing_days - a.median_processing_days;
      }

      if (sortOrder === "lowest") {
        return a.median_processing_days - b.median_processing_days;
      }

      return b.total_valid_applications - a.total_valid_applications;
    });
  }, [data, sortOrder]);

  const filteredServices = useMemo(() => {
    const query = serviceSearch.trim().toLowerCase();

    if (!query) return sortedServices;

    return sortedServices.filter((service) =>
      service.service_entity.toLowerCase().includes(query)
    );
  }, [sortedServices, serviceSearch]);

  const topServices = useMemo(() => {
    return [...(data?.services || [])]
      .sort(
        (a, b) =>
          b.median_processing_days - a.median_processing_days
      )
      .slice(0, 8);
  }, [data]);

  const selectedServiceTrends = useMemo(() => {
    return (temporalData?.trends || [])
      .filter((item) => item.service_entity === selectedService)
      .sort((a, b) => a.year - b.year);
  }, [temporalData, selectedService]);

  function navigateToPage(pageId) {
    setActivePage(pageId);
    setMobileMenuOpen(false);
    setServiceSearch("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  if (loading) {
    return (
      <div className="loading-screen">
        <div className="loading-spinner" />
        <h2>Loading OpsVision</h2>
        <p>Preparing operational analytics...</p>
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="loading-screen error-screen">
        <div className="error-icon">
          <AlertTriangle size={26} />
        </div>
        <h2>Unable to load dashboard</h2>
        <p>{error}</p>
        <button className="primary-button" onClick={() => fetchData()}>
          <RefreshCw size={16} />
          Try Again
        </button>
      </div>
    );
  }

  if (!data || !bottleneckData || !temporalData) {
    return null;
  }

  const pageInfo = PAGE_TITLES[activePage];
  const severitySummary = bottleneckData.severity_summary;

  return (
    <div className="app">
      {mobileMenuOpen && (
        <button
          className="mobile-overlay"
          aria-label="Close navigation"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      <aside className={`sidebar ${mobileMenuOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-icon">
            <Activity size={23} />
          </div>

          <div className="brand-text">
            <h2>OpsVision</h2>
            <span>Operations Intelligence</span>
          </div>

          <button
            className="mobile-close"
            aria-label="Close menu"
            onClick={() => setMobileMenuOpen(false)}
          >
            <X size={20} />
          </button>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav className="navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;

            return (
              <button
                key={item.id}
                className={`nav-item ${
                  activePage === item.id ? "active" : ""
                }`}
                onClick={() => navigateToPage(item.id)}
              >
                <Icon size={19} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <span className="status-dot" />
          API Connected
          <small>OpsVision v1.2.0</small>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="mobile-menu-button"
              aria-label="Open navigation"
              onClick={() => setMobileMenuOpen(true)}
            >
              <Menu size={21} />
            </button>

            <div>
              <p className="breadcrumb">
                Workspace <span>/</span> {pageInfo.title}
              </p>
              <h1>{pageInfo.title}</h1>
              <p className="subtitle">{pageInfo.subtitle}</p>
            </div>
          </div>

          <button
            className="refresh-button"
            onClick={() => fetchData(true)}
            disabled={refreshing}
          >
            <RefreshCw
              size={16}
              className={refreshing ? "spin" : ""}
            />
            {refreshing ? "Refreshing..." : "Refresh Data"}
          </button>
        </header>

        {error && (
          <div className="inline-error">
            <AlertTriangle size={16} />
            {error}
          </div>
        )}

        {activePage === "dashboard" && (
          <DashboardPage
            data={data}
            bottleneckData={bottleneckData}
            topServices={topServices}
            severitySummary={severitySummary}
            onNavigate={navigateToPage}
          />
        )}

        {activePage === "service-entities" && (
          <ServiceEntitiesPage
            services={filteredServices}
            totalServices={data.services.length}
            search={serviceSearch}
            setSearch={setServiceSearch}
            sortOrder={sortOrder}
            setSortOrder={setSortOrder}
          />
        )}

        {activePage === "performance-analytics" && (
          <PerformancePage
            yearlyData={data.yearly_trends}
            services={temporalData.services}
            selectedService={selectedService}
            setSelectedService={setSelectedService}
            selectedServiceTrends={selectedServiceTrends}
          />
        )}

        {activePage === "application-status" && (
          <ApplicationStatusPage statuses={data.statuses} />
        )}

        <footer className="footer">
          OpsVision <span>·</span> Operations Intelligence Platform
          <span>·</span> Historical data analysis
        </footer>
      </main>
    </div>
  );
}

function DashboardPage({
  data,
  bottleneckData,
  topServices,
  severitySummary,
  onNavigate,
}) {
  return (
    <>
      <section className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-top">
            <span>Total Applications</span>
            <div className="kpi-icon blue">
              <FileCheck size={20} />
            </div>
          </div>
          <h2>{formatNumber(data.total_applications)}</h2>
          <p>Recorded applications</p>
        </div>

        <div className="kpi-card">
          <div className="kpi-top">
            <span>Valid Durations</span>
            <div className="kpi-icon teal">
              <Activity size={20} />
            </div>
          </div>
          <h2>{formatNumber(data.valid_durations)}</h2>
          <p>Applications with valid processing time</p>
        </div>

        <div className="kpi-card">
          <div className="kpi-top">
            <span>Median Processing Time</span>
            <div className="kpi-icon purple">
              <Clock3 size={20} />
            </div>
          </div>
          <h2>
            {formatDays(data.median_processing_days)}
            <small> days</small>
          </h2>
          <p>Across valid processing records</p>
        </div>

        <div className="kpi-card">
          <div className="kpi-top">
            <span>Service Entities</span>
            <div className="kpi-icon orange">
              <Building2 size={20} />
            </div>
          </div>
          <h2>{data.service_entities_count}</h2>
          <p>Entities included in the dataset</p>
        </div>
      </section>

      <section className="charts-grid">
        <div className="panel">
          <PanelHeader
            title="Processing Time by Service"
            description="Median processing duration in days · Top 8"
          />

          <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={topServices}
                layout="vertical"
                margin={{ top: 5, right: 25, left: 15, bottom: 5 }}
              >
                <CartesianGrid
                  strokeDasharray="3 3"
                  horizontal={false}
                />
                <XAxis type="number" />
                <YAxis
                  type="category"
                  dataKey="service_entity"
                  width={155}
                  tick={{ fontSize: 10 }}
                />
                <Tooltip />
                <Bar
                  dataKey="median_processing_days"
                  name="Median days"
                  fill="#2563eb"
                  radius={[0, 5, 5, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel">
          <PanelHeader
            title="Application Status"
            description="Distribution by final status"
          />

          <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data.statuses}
                  dataKey="total_applications"
                  nameKey="final_status"
                  cx="50%"
                  cy="50%"
                  outerRadius={105}
                  innerRadius={60}
                  paddingAngle={2}
                >
                  {data.statuses.map((entry, index) => (
                    <Cell
                      key={entry.final_status}
                      fill={STATUS_COLORS[index % STATUS_COLORS.length]}
                    />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <button
            className="text-link"
            onClick={() => onNavigate("application-status")}
          >
            View status analysis
            <span>→</span>
          </button>
        </div>
      </section>

      <BottleneckSection
        bottleneckData={bottleneckData}
        severitySummary={severitySummary}
      />

      <section className="panel dashboard-summary">
        <PanelHeader
          title="Service Entity Overview"
          description="Explore detailed performance statistics for all service entities."
        />
        <div className="summary-action">
          <div>
            <strong>{data.service_entities_count} service entities</strong>
            <p>Available in the historical dataset</p>
          </div>
          <button
            className="primary-button"
            onClick={() => onNavigate("service-entities")}
          >
            Explore Services
            <span>→</span>
          </button>
        </div>
      </section>
    </>
  );
}

function BottleneckSection({ bottleneckData, severitySummary }) {
  return (
    <section className="panel bottleneck-panel">
      <div className="panel-header bottleneck-header">
        <div>
          <div className="section-title">
            <AlertTriangle size={19} />
            <h3>Operational Bottlenecks</h3>
          </div>
          <p>
            Services with median processing times above the overall median of{" "}
            <strong>{bottleneckData.overall_median_days} days</strong>
          </p>
        </div>

        <span className="bottleneck-count">
          {bottleneckData.bottlenecks_count} Detected
        </span>
      </div>

      <div className="severity-grid">
        <div className="severity-card high-card">
          <div className="severity-card-top">
            <span>High Severity</span>
            <ShieldAlert size={20} />
          </div>
          <h2>{severitySummary.high}</h2>
          <p>2x or more than overall median</p>
        </div>

        <div className="severity-card medium-card">
          <div className="severity-card-top">
            <span>Medium Severity</span>
            <AlertTriangle size={20} />
          </div>
          <h2>{severitySummary.medium}</h2>
          <p>1.5x to less than 2x</p>
        </div>

        <div className="severity-card low-card">
          <div className="severity-card-top">
            <span>Low Severity</span>
            <CheckCircle2 size={20} />
          </div>
          <h2>{severitySummary.low}</h2>
          <p>Above median but below 1.5x</p>
        </div>
      </div>

      <div className="table-wrapper">
        <table className="data-table bottleneck-table">
          <thead>
            <tr>
              <th>Service Entity</th>
              <th>Applications</th>
              <th>Median Days</th>
              <th>Above Overall</th>
              <th>Delay Ratio</th>
              <th>Severity</th>
            </tr>
          </thead>
          <tbody>
            {bottleneckData.bottlenecks.map((item) => (
              <tr key={item.service_entity}>
                <td className="service-name">{item.service_entity}</td>
                <td>{formatNumber(item.valid_applications)}</td>
                <td>
                  <strong>{formatDays(item.median_processing_days)}</strong>
                </td>
                <td>+{formatDays(item.days_above_overall)} days</td>
                <td>{item.delay_ratio}x</td>
                <td>
                  <span
                    className={`severity-badge ${getSeverityClass(
                      item.severity
                    )}`}
                  >
                    {item.severity}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="analysis-note">
        Severity levels are project-defined analytical indicators based on
        each service's median processing time relative to the overall median:
        High (2x or more), Medium (1.5x to less than 2x), and Low (above 1x
        but below 1.5x). They do not represent official SLAs or service
        performance standards.
      </p>
    </section>
  );
}

function ServiceEntitiesPage({
  services,
  totalServices,
  search,
  setSearch,
  sortOrder,
  setSortOrder,
}) {
  const averageMedian =
    services.length > 0
      ? services.reduce(
          (sum, item) => sum + Number(item.median_processing_days || 0),
          0
        ) / services.length
      : 0;

  const totalApplications = services.reduce(
    (sum, item) => sum + Number(item.total_valid_applications || 0),
    0
  );

  return (
    <>
      <section className="page-intro">
        <div>
          <h2>Service Performance Directory</h2>
          <p>
            Compare historical processing duration and application volume
            across service entities.
          </p>
        </div>
      </section>

      <section className="mini-stats-grid">
        <div className="mini-stat-card">
          <span>Total Services</span>
          <strong>{totalServices}</strong>
        </div>
        <div className="mini-stat-card">
          <span>Displayed Services</span>
          <strong>{services.length}</strong>
        </div>
        <div className="mini-stat-card">
          <span>Applications in Results</span>
          <strong>{formatNumber(totalApplications)}</strong>
        </div>
        <div className="mini-stat-card">
          <span>Average of Service Medians</span>
          <strong>{formatDays(averageMedian)} days</strong>
        </div>
      </section>

      <section className="panel">
        <PanelHeader
          title="All Service Entities"
          description="Search, sort, and compare service-level statistics."
        />

        <div className="table-toolbar">
          <div className="search-box">
            <Search size={17} />
            <input
              type="text"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search service entity..."
            />
          </div>

          <select
            className="sort-select"
            value={sortOrder}
            onChange={(event) => setSortOrder(event.target.value)}
            aria-label="Sort services"
          >
            <option value="highest">Highest median duration</option>
            <option value="lowest">Lowest median duration</option>
            <option value="volume">Highest application volume</option>
          </select>
        </div>

        {services.length > 0 ? (
          <div className="table-wrapper">
            <table className="data-table service-table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Service Entity</th>
                  <th>Valid Applications</th>
                  <th>Average Days</th>
                  <th>Median Days</th>
                </tr>
              </thead>
              <tbody>
                {services.map((service, index) => (
                  <tr key={service.service_entity}>
                    <td className="row-number">{index + 1}</td>
                    <td className="service-name">
                      {service.service_entity.trim()}
                    </td>
                    <td>
                      {formatNumber(service.total_valid_applications)}
                    </td>
                    <td>{formatDays(service.mean_processing_days)}</td>
                    <td>
                      <strong>
                        {formatDays(service.median_processing_days)}
                      </strong>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState message="No service entities match your search." />
        )}

        <p className="table-footnote">
          Processing durations are calculated from records with valid
          submission and completion dates.
        </p>
      </section>
    </>
  );
}

function PerformancePage({
  yearlyData,
  services,
  selectedService,
  setSelectedService,
  selectedServiceTrends,
}) {
  return (
    <>
      <section className="page-intro">
        <div>
          <h2>Historical Performance Trends</h2>
          <p>
            Review changes in median processing duration over time.
          </p>
        </div>
      </section>

      <section className="panel yearly-panel">
        <PanelHeader
          title="Overall Yearly Processing Trends"
          description="Median processing duration by submission year"
        />

        <div className="yearly-chart">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart
              data={yearlyData}
              margin={{ top: 10, right: 20, left: 5, bottom: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis
                dataKey="submission_year"
                tickFormatter={(value) =>
                  Number(value) === 2026 ? "2026*" : value
                }
              />
              <YAxis />
              <Tooltip
                labelFormatter={(year) =>
                  `Year: ${year}${Number(year) === 2026 ? " (Partial)" : ""}`
                }
              />
              <Line
                type="monotone"
                dataKey="median_processing_days"
                name="Median days"
                stroke="#2563eb"
                strokeWidth={3}
                dot={{ r: 4 }}
                activeDot={{ r: 6 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <p className="analysis-note">
        *2026 represents a partial reporting period. Data is available
        through October 19, 2026, and should not be directly compared
        with complete years.
        </p>
      </section>

      <section className="panel annual-trends-panel">
        <div className="panel-header annual-trends-header">
          <div>
            <h3>Annual Service Trends</h3>
            <p>
              Historical processing time and application volume for each
              service entity.
            </p>
          </div>

          <div className="service-selector">
            <label htmlFor="service-select">Select Service Entity</label>
            <select
              id="service-select"
              value={selectedService}
              onChange={(event) => setSelectedService(event.target.value)}
            >
              {services.map((service) => (
                <option key={service} value={service}>
                  {service}
                </option>
              ))}
            </select>
          </div>
        </div>

        {selectedServiceTrends.length > 0 ? (
          <>
            <div className="annual-chart-legend">
              <span className="legend-item">
                <span className="legend-dot median-dot" />
                Median Processing Days
              </span>
              <span className="legend-item">
                <span className="legend-dot volume-dot" />
                Number of Applications
              </span>
            </div>

            <div className="annual-trends-chart">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart
                  data={selectedServiceTrends}
                  margin={{
                    top: 10,
                    right: 20,
                    left: 5,
                    bottom: 5,
                  }}
                >
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="year" tick={{ fontSize: 11 }} />
                  <YAxis
                    yAxisId="days"
                    orientation="left"
                    label={{
                      value: "Median Days",
                      angle: -90,
                      position: "insideLeft",
                      style: { fontSize: 11 },
                    }}
                  />
                  <YAxis
                    yAxisId="applications"
                    orientation="right"
                    label={{
                      value: "Applications",
                      angle: 90,
                      position: "insideRight",
                      style: { fontSize: 11 },
                    }}
                  />
                  <Tooltip
                    formatter={(value, name) => [
                      Number(value).toLocaleString(),
                      name,
                    ]}
                    labelFormatter={(year) => `Year: ${year}`}
                  />
                  <Bar
                    yAxisId="applications"
                    dataKey="application_count"
                    name="Applications"
                    fill="#cbd5e1"
                    barSize={30}
                    radius={[4, 4, 0, 0]}
                  />
                  <Line
                    yAxisId="days"
                    type="monotone"
                    dataKey="median_days"
                    name="Median Processing Days"
                    stroke="#2563eb"
                    strokeWidth={3}
                    dot={{ r: 4, fill: "#2563eb" }}
                    activeDot={{ r: 6 }}
                  />
                </ComposedChart>
              </ResponsiveContainer>
            </div>

            <div className="trend-summary">
              <div>
                <span>Years Available</span>
                <strong>{selectedServiceTrends.length}</strong>
              </div>
              <div>
                <span>First Recorded Year</span>
                <strong>{selectedServiceTrends[0].year}</strong>
              </div>
              <div>
                <span>Latest Recorded Year</span>
                <strong>
                  {selectedServiceTrends[selectedServiceTrends.length - 1].year}
                </strong>
              </div>
            </div>

            <p className="analysis-note">
              Annual service statistics include service-year groups with at
              least 100 valid processing records. The displayed historical
              analysis covers 2011–2025.
            </p>
          </>
        ) : (
          <EmptyState message="No annual trend data available for this service." />
        )}
      </section>
    </>
  );
}

function ApplicationStatusPage({ statuses }) {
  const totalApplications = statuses.reduce(
    (sum, item) => sum + Number(item.total_applications || 0),
    0
  );

  const validDurations = statuses.reduce(
    (sum, item) => sum + Number(item.valid_durations || 0),
    0
  );

  const chartData = [...statuses].sort(
    (a, b) => b.total_applications - a.total_applications
  );

  return (
    <>
      <section className="page-intro">
        <div>
          <h2>Final Status Analysis</h2>
          <p>
            Understand how recorded applications are distributed across
            their final statuses.
          </p>
        </div>
      </section>

      <section className="mini-stats-grid">
        <div className="mini-stat-card">
          <span>Total Applications</span>
          <strong>{formatNumber(totalApplications)}</strong>
        </div>
        <div className="mini-stat-card">
          <span>Valid Processing Durations</span>
          <strong>{formatNumber(validDurations)}</strong>
        </div>
        <div className="mini-stat-card">
          <span>Distinct Final Statuses</span>
          <strong>{statuses.length}</strong>
        </div>
      </section>

      <section className="charts-grid status-charts-grid">
        <div className="panel">
          <PanelHeader
            title="Status Distribution"
            description="Share of recorded applications by final status"
          />

          <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={statuses}
                  dataKey="total_applications"
                  nameKey="final_status"
                  cx="50%"
                  cy="50%"
                  outerRadius={110}
                  innerRadius={62}
                  paddingAngle={2}
                >
                  {statuses.map((entry, index) => (
                    <Cell
                      key={entry.final_status}
                      fill={STATUS_COLORS[index % STATUS_COLORS.length]}
                    />
                  ))}
                </Pie>
                <Tooltip
                  formatter={(value) => formatNumber(value)}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel">
          <PanelHeader
            title="Applications by Status"
            description="Recorded application count for each final status"
          />

          <div className="status-bar-chart">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={chartData}
                layout="vertical"
                margin={{ top: 5, right: 20, left: 15, bottom: 5 }}
              >
                <CartesianGrid
                  strokeDasharray="3 3"
                  horizontal={false}
                />
                <XAxis type="number" />
                <YAxis
                  type="category"
                  dataKey="final_status"
                  width={145}
                  tick={{ fontSize: 10 }}
                />
                <Tooltip />
                <Bar
                  dataKey="total_applications"
                  name="Applications"
                  fill="#2563eb"
                  radius={[0, 5, 5, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      <section className="panel">
        <PanelHeader
          title="Status Breakdown"
          description="Application counts and valid processing records by final status."
        />

        <div className="table-wrapper">
          <table className="data-table">
            <thead>
              <tr>
                <th>Final Status</th>
                <th>Total Applications</th>
                <th>Valid Durations</th>
                <th>Records Without Valid Duration</th>
                <th>Share of Applications</th>
              </tr>
            </thead>
            <tbody>
              {chartData.map((item, index) => {
                const total = Number(item.total_applications || 0);
                const valid = Number(item.valid_durations || 0);
                const share =
                  totalApplications > 0
                    ? (total / totalApplications) * 100
                    : 0;

                return (
                  <tr key={item.final_status}>
                    <td>
                      <span className="status-name">
                        <span
                          className="status-color-dot"
                          style={{
                            background:
                              STATUS_COLORS[index % STATUS_COLORS.length],
                          }}
                        />
                        {item.final_status}
                      </span>
                    </td>
                    <td>{formatNumber(total)}</td>
                    <td>{formatNumber(valid)}</td>
                    <td>{formatNumber(Math.max(0, total - valid))}</td>
                    <td>{share.toFixed(2)}%</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        <p className="analysis-note">
          Valid durations are records with usable processing-time values.
          A final status does not necessarily indicate whether an application
          has a valid processing duration.
        </p>
      </section>
    </>
  );
}

export default App;
