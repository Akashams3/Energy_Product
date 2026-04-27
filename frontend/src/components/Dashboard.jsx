import { motion } from 'framer-motion';
import { LayoutDashboard } from 'lucide-react';
import {
  PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend,
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
} from 'recharts';
import clsx from 'clsx';

const SOURCE_HEX = {
  Solar: '#facc15',
  EB: '#39ff14',
  Battery: '#60a5fa',
  Mixed: '#c084fc',
};

// ── Custom Pie label in center (donut style) ──────────────────
function CenterLabel({ viewBox, utilPct }) {
  const { cx, cy } = viewBox ?? {};
  if (!cx || !cy) return null;
  return (
    <text x={cx} y={cy} textAnchor="middle" dominantBaseline="middle">
      <tspan x={cx} dy="-0.4em" fontSize="28" fontWeight="bold" fill="white" fontFamily="Syne, sans-serif">
        {utilPct}%
      </tspan>
      <tspan x={cx} dy="1.5em" fontSize="11" fill="#6b7280" fontFamily="monospace">
        UTILIZED
      </tspan>
    </text>
  );
}

// ── Custom Bar tooltip ────────────────────────────────────────
function CustomBarTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-[#111] border border-white/10 rounded-xl p-3 text-xs font-mono shadow-xl">
      <div className="text-white font-bold mb-1">{label}</div>
      <div className="text-neon">kWh: {payload[0]?.value?.toFixed(2)}</div>
      {payload[1] && <div className="text-yellow-400">Cost: ₹{payload[1]?.value?.toFixed(0)}</div>}
    </div>
  );
}

export default function Dashboard({ scheduleData }) {
  if (!scheduleData) {
    return (
      <div className="space-y-6">
        <div>
          <h2 className="font-syne font-bold text-2xl text-white flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-neon/10 border border-neon/30 flex items-center justify-center">
              <LayoutDashboard className="w-4 h-4 text-neon" />
            </div>
            DASHBOARD
          </h2>
          <p className="text-sm text-textMuted font-outfit mt-2 ml-11">
            Visual breakdown of your energy usage.
          </p>
        </div>
        <div className="glass-card p-16 flex flex-col items-center justify-center text-center border-dashed">
          <LayoutDashboard className="w-12 h-12 text-white/10 mb-4" />
          <p className="text-textMuted font-outfit">Generate a schedule first to see your dashboard.</p>
        </div>
      </div>
    );
  }

  const { schedule, total_monthly_cost, total_monthly_units, budget, budget_utilization_pct, savings, energy_breakdown } = scheduleData;

  const utilPct = Math.min(Math.round(budget_utilization_pct || 0), 100);
  const remaining = Math.max(100 - utilPct, 0);

  // ── Pie data: utilized vs remaining budget ────────────────
  const pieData = [
    { name: 'Utilized', value: utilPct },
    { name: 'Remaining', value: remaining },
  ];
  const PIE_COLORS = ['#39ff14', '#1a1a1a'];

  // ── Bar data: per appliance monthly_units + monthly_cost ──
  const barData = (schedule || [])
    .slice()
    .sort((a, b) => b.monthly_units - a.monthly_units)
    .map(item => ({
      name: item.appliance_name.length > 14 ? item.appliance_name.slice(0, 13) + '…' : item.appliance_name,
      fullName: item.appliance_name,
      kWh: parseFloat(item.monthly_units.toFixed(2)),
      cost: parseFloat(item.monthly_cost.toFixed(0)),
      source: item.energy_source,
    }));

  // ── Energy source pie (if breakdown exists) ───────────────
  const sourcePieData = energy_breakdown
    ? [
        energy_breakdown.solar_kwh > 0 && { name: 'Solar', value: parseFloat(energy_breakdown.solar_kwh.toFixed(2)), color: SOURCE_HEX.Solar },
        energy_breakdown.eb_kwh > 0 && { name: 'EB', value: parseFloat(energy_breakdown.eb_kwh.toFixed(2)), color: SOURCE_HEX.EB },
        energy_breakdown.battery_kwh > 0 && { name: 'Battery', value: parseFloat(energy_breakdown.battery_kwh.toFixed(2)), color: SOURCE_HEX.Battery },
      ].filter(Boolean)
    : [];

  return (
    <div className="space-y-6">
      {/* ── TITLE ──────────────────────────────────────────── */}
      <div>
        <h2 className="font-syne font-bold text-2xl text-white flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-neon/10 border border-neon/30 flex items-center justify-center">
            <LayoutDashboard className="w-4 h-4 text-neon" />
          </div>
          DASHBOARD
        </h2>
        <p className="text-sm text-textMuted font-outfit mt-2 ml-11">
          Visual breakdown of your energy usage and budget.
        </p>
      </div>

      {/* ── STAT CARDS ─────────────────────────────────────── */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0 }} className="glass-card p-4 relative overflow-hidden">
          <div className="absolute top-0 right-0 w-16 h-16 bg-neon/10 blur-xl rounded-full" />
          <span className="text-[10px] font-mono text-textMuted uppercase">Total Units</span>
          <div className="font-syne text-2xl text-white font-bold mt-1">{total_monthly_units?.toFixed(1)}</div>
          <div className="text-[10px] text-textMuted mt-1 font-mono">kWh / month</div>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.05 }} className="glass-card p-4">
          <span className="text-[10px] font-mono text-textMuted uppercase">Monthly Cost</span>
          <div className="font-syne text-2xl text-white font-bold mt-1">₹{total_monthly_cost?.toFixed(0)}</div>
          <div className="text-[10px] text-textMuted mt-1 font-mono">of ₹{budget} budget</div>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="glass-card p-4">
          <span className="text-[10px] font-mono text-textMuted uppercase">Budget Used</span>
          <div className={clsx('font-syne text-2xl font-bold mt-1', utilPct > 90 ? 'text-red-400' : utilPct > 70 ? 'text-yellow-400' : 'text-neon')}>
            {utilPct}%
          </div>
          <div className="text-[10px] text-textMuted mt-1 font-mono">{remaining}% remaining</div>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }} className="glass-card p-4">
          <span className="text-[10px] font-mono text-textMuted uppercase">Savings</span>
          <div className={clsx('font-syne text-2xl font-bold mt-1', savings >= 0 ? 'text-neon' : 'text-red-400')}>
            ₹{Math.abs(savings || 0).toFixed(0)}
          </div>
          <div className="text-[10px] text-textMuted mt-1 font-mono">{savings >= 0 ? 'surplus' : 'over budget'}</div>
        </motion.div>
      </div>

      {/* ── PIE CHARTS ROW ─────────────────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">

        {/* Budget Utilization Donut */}
        <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.2 }} className="glass-card p-5">
          <h4 className="font-syne font-bold text-sm uppercase text-white/60 mb-4">Budget Utilization</h4>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                innerRadius={70}
                outerRadius={95}
                startAngle={90}
                endAngle={-270}
                dataKey="value"
                strokeWidth={0}
                labelLine={false}
                label={(props) => props.index === 0 ? <CenterLabel viewBox={props.viewBox} utilPct={utilPct} /> : null}
              >
                {pieData.map((entry, i) => (
                  <Cell key={i} fill={PIE_COLORS[i]} />
                ))}
              </Pie>
              <Tooltip
                formatter={(val, name) => [`${val}%`, name]}
                contentStyle={{ background: '#111', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 12, fontFamily: 'monospace', fontSize: 12 }}
                itemStyle={{ color: '#fff' }}
              />
            </PieChart>
          </ResponsiveContainer>
          <div className="flex justify-center gap-6 text-xs font-mono mt-1">
            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-neon" /> Utilized {utilPct}%</span>
            <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-[#1a1a1a] border border-white/10" /> Remaining {remaining}%</span>
          </div>
        </motion.div>

        {/* Energy Source Donut */}
        {sourcePieData.length > 0 ? (
          <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.25 }} className="glass-card p-5">
            <h4 className="font-syne font-bold text-sm uppercase text-white/60 mb-4">Energy Source Mix</h4>
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie
                  data={sourcePieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={70}
                  outerRadius={95}
                  startAngle={90}
                  endAngle={-270}
                  dataKey="value"
                  strokeWidth={0}
                >
                  {sourcePieData.map((entry, i) => (
                    <Cell key={i} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  formatter={(val, name) => [`${val} kWh`, name]}
                  contentStyle={{ background: '#111', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 12, fontFamily: 'monospace', fontSize: 12 }}
                  itemStyle={{ color: '#fff' }}
                />
                <Legend
                  iconType="circle"
                  iconSize={10}
                  formatter={(val) => <span style={{ color: '#9ca3af', fontFamily: 'monospace', fontSize: 11 }}>{val}</span>}
                />
              </PieChart>
            </ResponsiveContainer>
          </motion.div>
        ) : (
          <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.25 }} className="glass-card p-5 flex items-center justify-center">
            <p className="text-textMuted font-mono text-sm">No energy source breakdown available.</p>
          </motion.div>
        )}
      </div>

      {/* ── BAR CHART: Per Appliance kWh ───────────────────── */}
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }} className="glass-card p-5">
        <div className="flex items-center justify-between mb-4">
          <h4 className="font-syne font-bold text-sm uppercase text-white/60">Per Appliance — Monthly kWh & Cost</h4>
          <div className="flex gap-4 text-[10px] font-mono">
            <span className="flex items-center gap-1.5"><span className="w-3 h-2 rounded bg-neon" /> kWh</span>
            <span className="flex items-center gap-1.5"><span className="w-3 h-2 rounded bg-yellow-400" /> ₹ Cost</span>
          </div>
        </div>
        <ResponsiveContainer width="100%" height={Math.max(280, barData.length * 42)}>
          <BarChart
            data={barData}
            layout="vertical"
            margin={{ top: 0, right: 60, left: 10, bottom: 0 }}
            barCategoryGap="25%"
            barGap={3}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" horizontal={false} />
            <XAxis
              type="number"
              tick={{ fill: '#6b7280', fontSize: 10, fontFamily: 'monospace' }}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              type="category"
              dataKey="name"
              width={110}
              tick={{ fill: '#9ca3af', fontSize: 11, fontFamily: 'monospace' }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip content={<CustomBarTooltip />} cursor={{ fill: 'rgba(255,255,255,0.03)' }} />
            <Bar dataKey="kWh" fill="#39ff14" radius={[0, 4, 4, 0]} maxBarSize={14}>
              {barData.map((entry, i) => (
                <Cell key={i} fill={SOURCE_HEX[entry.source] || '#39ff14'} />
              ))}
            </Bar>
            <Bar dataKey="cost" fill="#facc15" radius={[0, 4, 4, 0]} maxBarSize={14} />
          </BarChart>
        </ResponsiveContainer>
        <p className="text-[10px] font-mono text-textMuted mt-3">
          Bar color = energy source (🟢 EB · 🟡 Solar · 🔵 Battery · 🟣 Mixed)
        </p>
      </motion.div>

      {/* ── APPLIANCE TABLE ────────────────────────────────── */}
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.35 }} className="glass-card p-5">
        <h4 className="font-syne font-bold text-sm uppercase text-white/60 mb-4">Appliance Summary</h4>
        <div className="overflow-x-auto">
          <table className="w-full text-xs font-mono">
            <thead>
              <tr className="text-textMuted border-b border-white/5">
                <th className="text-left pb-2 pr-4">Appliance</th>
                <th className="text-right pb-2 pr-4">Hours/day</th>
                <th className="text-right pb-2 pr-4">kWh/mo</th>
                <th className="text-right pb-2 pr-4">Cost/mo</th>
                <th className="text-right pb-2">Source</th>
              </tr>
            </thead>
            <tbody>
              {(schedule || []).map((item, i) => (
                <tr key={i} className="border-b border-white/5 hover:bg-white/[0.02] transition-colors">
                  <td className="py-2 pr-4 text-white">
                    {item.appliance_name}
                    {item.quantity > 1 && <span className="ml-1 text-white/30">x{item.quantity}</span>}
                  </td>
                  <td className="py-2 pr-4 text-right text-white/70">{item.daily_hours}h</td>
                  <td className="py-2 pr-4 text-right text-neon">{item.monthly_units}</td>
                  <td className="py-2 pr-4 text-right text-white/70">₹{item.monthly_cost}</td>
                  <td className="py-2 text-right">
                    <span style={{ color: SOURCE_HEX[item.energy_source] || '#39ff14' }}>
                      {item.energy_source || 'EB'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr className="border-t border-white/10 text-white font-bold">
                <td className="pt-3 pr-4">TOTAL</td>
                <td className="pt-3 pr-4 text-right text-white/50">—</td>
                <td className="pt-3 pr-4 text-right text-neon">{total_monthly_units?.toFixed(2)}</td>
                <td className="pt-3 pr-4 text-right">₹{total_monthly_cost?.toFixed(0)}</td>
                <td />
              </tr>
            </tfoot>
          </table>
        </div>
      </motion.div>
    </div>
  );
}
