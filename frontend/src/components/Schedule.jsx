import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Play, Loader2, Sparkles, Clock, IndianRupee, Zap, Info, ArrowRight, AlertTriangle, Sun, BatteryCharging, ChevronDown, ChevronUp, Home, TrendingDown } from 'lucide-react';
import clsx from 'clsx';

const API_BASE = 'http://localhost:8000/api';

const SOURCE_COLORS = {
  Solar: { bg: 'bg-yellow-400', text: 'text-yellow-400', border: 'border-yellow-400/30' },
  EB: { bg: 'bg-neon', text: 'text-neon', border: 'border-neon/30' },
  Battery: { bg: 'bg-blue-400', text: 'text-blue-400', border: 'border-blue-400/30' },
  Mixed: { bg: 'bg-purple-400', text: 'text-purple-400', border: 'border-purple-400/30' },
};

export default function Schedule({ energySources, season, mode, budget, prefText, onScheduleGenerated }) {
  const [scheduleData, setScheduleData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [expandedId, setExpandedId] = useState(null);
  const [viewMode, setViewMode] = useState('list');
  const [prevScheduleData, setPrevScheduleData] = useState(null);

  const generate = async () => {
    setLoading(true);
    setError('');
    if (scheduleData) setPrevScheduleData(scheduleData);
    try {
      const body = {};
      if (energySources) body.energy_sources = energySources;
      if (season) body.season = season;
      if (mode) body.mode = mode;
      if (budget) body.monthly_budget = budget;
      if (prefText !== undefined) body.preferences_text = prefText;

      const res = await fetch(`${API_BASE}/generate-schedule`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail?.error?.message || data.detail || 'Failed to generate schedule');
      setScheduleData(data);
      if (onScheduleGenerated) onScheduleGenerated(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  // Group schedule by room
  const getByRoom = () => {
    if (!scheduleData?.schedule) return {};
    return scheduleData.schedule.reduce((acc, item) => {
      const room = item.room || 'Unassigned';
      if (!acc[room]) acc[room] = [];
      acc[room].push(item);
      return acc;
    }, {});
  };

  if (!scheduleData && !loading && !error) {
    return (
      <div className="space-y-6">
        <div>
          <h2 className="font-syne font-bold text-2xl text-white flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-neon/10 border border-neon/30 flex items-center justify-center">
              <Sparkles className="w-4 h-4 text-neon" />
            </div>
            AI SCHEDULE
          </h2>
          <p className="text-sm text-textMuted font-outfit mt-2 ml-11">
            Generate your personalized energy schedule based on all your inputs.
          </p>
        </div>

        <div className="glass-card p-12 flex flex-col items-center justify-center text-center border-dashed">
          <div className="w-20 h-20 rounded-2xl bg-neon/10 border border-neon/20 flex items-center justify-center mb-6 neon-glow">
            <Sparkles className="w-10 h-10 text-neon" />
          </div>
          <h3 className="font-syne text-2xl text-white font-bold mb-2">READY TO COMPUTE</h3>
          <p className="text-textMuted font-outfit max-w-md mb-8">
            Make sure you've added appliances, configured energy sources, selected your season, and written your daily preferences. The AI will analyze everything to create your perfect schedule.
          </p>
          <button onClick={generate} className="btn-primary flex items-center gap-3 text-lg px-8 py-4" id="btn-generate">
            <Play className="w-5 h-5 fill-black" />
            GENERATE SCHEDULE
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h2 className="font-syne font-bold text-2xl text-white flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-neon/10 border border-neon/30 flex items-center justify-center">
            <Sparkles className="w-4 h-4 text-neon" />
          </div>
          AI SCHEDULE
        </h2>
        <button
          onClick={generate}
          disabled={loading}
          className="btn-secondary py-2 text-sm flex items-center gap-2"
          id="btn-regenerate"
        >
          {loading ? <Loader2 className="w-4 h-4 animate-spin text-neon" /> : <Play className="w-4 h-4" />}
          RE-COMPUTE
        </button>
      </div>

      {/* Error */}
      {error && (
        <div className="p-6 bg-red-500/10 border border-red-500/20 rounded-xl text-red-400 font-mono text-sm">
          <AlertTriangle className="w-5 h-5 inline mr-2" />
          {error}
        </div>
      )}

      {/* Loading */}
      {loading && (
        <div className="glass-card p-16 flex flex-col items-center justify-center">
          <Loader2 className="w-16 h-16 text-neon animate-spin mb-6" />
          <p className="font-mono text-neon text-sm uppercase tracking-widest neon-pulse">Analyzing preferences with AI...</p>
          <p className="font-outfit text-textMuted text-xs mt-2">This may take 10-20 seconds</p>
        </div>
      )}

      {/* Results */}
      {scheduleData && !loading && (
        <>
          {/* ── POWER CUT BANNER ──────────────────────────── */}
          {scheduleData.power_cut && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className="p-4 bg-red-500/10 border border-red-500/30 rounded-xl"
            >
              <div className="flex items-center gap-2 mb-2">
                <AlertTriangle className="w-5 h-5 text-red-400" />
                <h4 className="font-syne font-bold text-red-400 uppercase tracking-wider">Power Cut Mode Active</h4>
              </div>
              <p className="text-sm text-red-300/80 font-outfit">
                EB grid is unavailable. Battery cannot recharge. Schedule has been adapted to run only on solar energy (6 AM – 6 PM). High-power appliances are minimized or disabled.
              </p>
            </motion.div>
          )}

          {/* ── WHAT CHANGED (Power Cut Comparison) ──────────── */}
          {scheduleData.power_cut && prevScheduleData && !prevScheduleData.power_cut && (
            <PowerCutChangeSummary current={scheduleData} previous={prevScheduleData} />
          )}
          {/* ── STATS CARDS ──────────────────────────────── */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <div className="glass-card p-4 relative overflow-hidden">
              <div className="absolute top-0 right-0 w-16 h-16 bg-neon/10 blur-xl rounded-full" />
              <span className="text-[10px] font-mono text-textMuted uppercase">Monthly Cost</span>
              <div className="font-syne text-2xl text-white font-bold mt-1">₹{scheduleData.total_monthly_cost?.toFixed(0) || 0}</div>
              <div className="text-[10px] text-neon mt-1 font-mono">/ ₹{scheduleData.budget} budget</div>
            </div>
            <div className="glass-card p-4">
              <span className="text-[10px] font-mono text-textMuted uppercase">Consumption</span>
              <div className="font-syne text-2xl text-white font-bold mt-1">{scheduleData.total_monthly_units?.toFixed(1) || 0}</div>
              <div className="text-[10px] text-textMuted mt-1 font-mono">kWh/month</div>
            </div>
            <div className="glass-card p-4">
              <span className="text-[10px] font-mono text-textMuted uppercase">Savings</span>
              <div className={clsx("font-syne text-2xl font-bold mt-1", scheduleData.savings >= 0 ? "text-neon" : "text-red-400")}>
                ₹{Math.abs(scheduleData.savings || 0).toFixed(0)}
              </div>
              <div className="text-[10px] text-textMuted mt-1 font-mono">{scheduleData.savings >= 0 ? 'Surplus' : 'Over budget'}</div>
            </div>
            <div className="glass-card p-4">
              <span className="text-[10px] font-mono text-textMuted uppercase">Season</span>
              <div className="font-syne text-2xl text-white font-bold mt-1 capitalize">{scheduleData.season || 'N/A'}</div>
              <div className="text-[10px] text-textMuted mt-1 font-mono">{scheduleData.mode} mode</div>
            </div>
          </div>

          {/* ── ENERGY BREAKDOWN ─────────────────────────── */}
          {scheduleData.energy_breakdown && (
            <div className="glass-card p-5">
              <h4 className="font-syne font-bold text-sm uppercase text-white/60 mb-4">Energy Source Breakdown</h4>
              <div className="flex gap-1 h-8 rounded-full overflow-hidden bg-black/30 mb-4">
                {scheduleData.energy_breakdown.solar_percentage > 0 && (
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${scheduleData.energy_breakdown.solar_percentage}%` }}
                    className="bg-yellow-400 rounded-l-full flex items-center justify-center"
                    title={`Solar: ${scheduleData.energy_breakdown.solar_percentage}%`}
                  >
                    {scheduleData.energy_breakdown.solar_percentage > 10 && (
                      <span className="text-[10px] font-mono text-black font-bold">☀ {scheduleData.energy_breakdown.solar_percentage}%</span>
                    )}
                  </motion.div>
                )}
                {scheduleData.energy_breakdown.eb_percentage > 0 && (
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${scheduleData.energy_breakdown.eb_percentage}%` }}
                    className="bg-neon flex items-center justify-center"
                    title={`EB: ${scheduleData.energy_breakdown.eb_percentage}%`}
                  >
                    {scheduleData.energy_breakdown.eb_percentage > 10 && (
                      <span className="text-[10px] font-mono text-black font-bold">⚡ {scheduleData.energy_breakdown.eb_percentage}%</span>
                    )}
                  </motion.div>
                )}
                {scheduleData.energy_breakdown.battery_percentage > 0 && (
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${scheduleData.energy_breakdown.battery_percentage}%` }}
                    className="bg-blue-400 rounded-r-full flex items-center justify-center"
                    title={`Battery: ${scheduleData.energy_breakdown.battery_percentage}%`}
                  >
                    {scheduleData.energy_breakdown.battery_percentage > 10 && (
                      <span className="text-[10px] font-mono text-black font-bold">🔋 {scheduleData.energy_breakdown.battery_percentage}%</span>
                    )}
                  </motion.div>
                )}
              </div>
              <div className="flex gap-6 text-xs font-mono">
                <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded bg-yellow-400" /> Solar: {scheduleData.energy_breakdown.solar_kwh} kWh</span>
                <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded bg-neon" /> EB: {scheduleData.energy_breakdown.eb_kwh} kWh</span>
                <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded bg-blue-400" /> Battery: {scheduleData.energy_breakdown.battery_kwh} kWh</span>
              </div>
            </div>
          )}

          {/* ── AI INSIGHTS ──────────────────────────────── */}
          <div className="glass-card p-5 border-neon/10">
            <div className="flex items-center gap-2 mb-3">
              <Sparkles className="w-5 h-5 text-neon" />
              <h4 className="font-syne font-bold text-white text-sm uppercase">AI Insights</h4>
            </div>
            <ul className="space-y-2">
              {(scheduleData.trade_offs || []).map((insight, i) => (
                <li key={i} className="flex gap-2 text-sm text-white/80 font-outfit">
                  <ArrowRight className="w-4 h-4 text-neon shrink-0 mt-0.5" />
                  <span>{insight}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* ── VIEW TOGGLE ──────────────────────────────── */}
          <div className="flex gap-2">
            <button
              onClick={() => setViewMode('list')}
              className={clsx(
                'px-4 py-2 rounded-lg font-syne text-xs uppercase transition-all border',
                viewMode === 'list' ? 'bg-neon/10 text-neon border-neon/30' : 'text-white/40 border-white/5 hover:border-white/20'
              )}
            >
              List View
            </button>
            <button
              onClick={() => setViewMode('room')}
              className={clsx(
                'px-4 py-2 rounded-lg font-syne text-xs uppercase transition-all border',
                viewMode === 'room' ? 'bg-neon/10 text-neon border-neon/30' : 'text-white/40 border-white/5 hover:border-white/20'
              )}
            >
              <Home className="w-3 h-3 inline mr-1" /> Room View
            </button>
          </div>

          {/* ── SCHEDULE LIST ────────────────────────────── */}
          {viewMode === 'list' ? (
            <div className="space-y-3">
              {(scheduleData.schedule || []).map((item, idx) => (
                <ScheduleItem key={`${item.appliance_id}-${idx}`} item={item} idx={idx} expandedId={expandedId} setExpandedId={setExpandedId} />
              ))}
            </div>
          ) : (
            /* Room View */
            <div className="space-y-6">
              {Object.entries(getByRoom()).map(([room, items]) => (
                <div key={room} className="glass-card p-5">
                  <h4 className="font-syne font-bold text-white text-lg mb-4 flex items-center gap-2">
                    <Home className="w-5 h-5 text-neon" />
                    {room}
                    <span className="text-xs font-mono text-textMuted ml-2">({items.length} devices)</span>
                  </h4>
                  <div className="space-y-3">
                    {items.map((item, idx) => (
                      <ScheduleItem key={`${item.appliance_id}-${idx}`} item={item} idx={idx} expandedId={expandedId} setExpandedId={setExpandedId} compact />
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* ── SUMMARY ──────────────────────────────────── */}
          {scheduleData.summary && (
            <div className="glass-card p-5 border-neon/10">
              <p className="text-sm text-white/70 font-outfit leading-relaxed">{scheduleData.summary}</p>
            </div>
          )}
        </>
      )}
    </div>
  );
}


function PowerCutChangeSummary({ current, previous }) {
  // Build a map of previous schedule by appliance_id
  const prevMap = {};
  (previous.schedule || []).forEach(item => { prevMap[item.appliance_id] = item; });

  const changes = (current.schedule || []).map(item => {
    const prev = prevMap[item.appliance_id];
    if (!prev) return null;
    const hoursDiff = item.daily_hours - prev.daily_hours;
    const costDiff = item.monthly_cost - prev.monthly_cost;
    if (Math.abs(hoursDiff) < 0.1) return null;
    return { name: item.appliance_name, hoursDiff, costDiff, prevHours: prev.daily_hours, newHours: item.daily_hours, prevSource: prev.energy_source, newSource: item.energy_source };
  }).filter(Boolean);

  const totalHoursDiff = current.total_daily_hours - previous.total_daily_hours;
  const totalCostDiff = current.total_monthly_cost - previous.total_monthly_cost;

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="glass-card p-5 border-red-500/20"
    >
      <div className="flex items-center gap-2 mb-4">
        <TrendingDown className="w-5 h-5 text-red-400" />
        <h4 className="font-syne font-bold text-white uppercase tracking-wider">What Changed Due to Power Cut</h4>
      </div>

      {/* Overall impact */}
      <div className="grid grid-cols-2 gap-3 mb-4">
        <div className="p-3 bg-red-500/10 border border-red-500/20 rounded-lg">
          <div className="text-[10px] font-mono text-textMuted uppercase">Total Hours Change</div>
          <div className={clsx('font-syne text-xl font-bold', totalHoursDiff < 0 ? 'text-red-400' : 'text-neon')}>
            {totalHoursDiff > 0 ? '+' : ''}{totalHoursDiff.toFixed(1)}h/day
          </div>
        </div>
        <div className="p-3 bg-red-500/10 border border-red-500/20 rounded-lg">
          <div className="text-[10px] font-mono text-textMuted uppercase">Monthly Cost Change</div>
          <div className={clsx('font-syne text-xl font-bold', totalCostDiff < 0 ? 'text-neon' : 'text-red-400')}>
            {totalCostDiff > 0 ? '+' : ''}₹{Math.abs(totalCostDiff).toFixed(0)}
          </div>
          <div className="text-[10px] font-mono text-textMuted">{totalCostDiff <= 0 ? 'saved' : 'extra'}</div>
        </div>
      </div>

      {/* Per-appliance changes */}
      {changes.length > 0 ? (
        <div className="space-y-2">
          <div className="text-[10px] font-mono text-textMuted uppercase mb-2">Per-Appliance Impact</div>
          {changes.map((c, i) => (
            <div key={i} className="flex items-center justify-between p-3 bg-black/30 rounded-lg border border-white/5">
              <div>
                <div className="font-syne text-sm text-white font-bold">{c.name}</div>
                <div className="text-xs font-mono text-textMuted">
                  {c.prevHours}h → {c.newHours}h/day
                  {c.prevSource !== c.newSource && (
                    <span className="ml-2 text-yellow-400">{c.prevSource} → {c.newSource}</span>
                  )}
                </div>
              </div>
              <div className={clsx('font-mono text-sm font-bold', c.hoursDiff < 0 ? 'text-red-400' : 'text-neon')}>
                {c.hoursDiff > 0 ? '+' : ''}{c.hoursDiff.toFixed(1)}h
              </div>
            </div>
          ))}
        </div>
      ) : (
        <p className="text-sm text-textMuted font-outfit">No significant per-appliance changes detected.</p>
      )}

      <div className="mt-4 pt-3 border-t border-white/5 text-xs font-mono text-red-400/70">
        ⚠ This comparison is between your last normal schedule and the current power cut schedule.
      </div>
    </motion.div>
  );
}

function ScheduleItem({ item, idx, expandedId, setExpandedId, compact }) {
  const isExpanded = expandedId === `${item.appliance_id}-${idx}`;
  const sourceStyle = SOURCE_COLORS[item.energy_source] || SOURCE_COLORS.EB;

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: idx * 0.05 }}
      className="bg-surface border border-white/5 hover:border-white/15 transition-colors rounded-xl overflow-hidden cursor-pointer"
      onClick={() => setExpandedId(isExpanded ? null : `${item.appliance_id}-${idx}`)}
    >
      <div className={clsx("p-4 flex items-center justify-between", compact && "py-3")}>
        <div className="flex items-center gap-4">
          <div className="w-10 h-10 rounded-lg bg-white/5 flex items-center justify-center">
            <Zap className={clsx("w-5 h-5", sourceStyle.text)} />
          </div>
          <div>
            <div className="font-syne text-white font-bold text-sm flex items-center gap-2">
              {item.appliance_name}
              {item.quantity > 1 && (
                <span className="text-[10px] font-mono bg-white/10 px-1.5 py-0.5 rounded">x{item.quantity}</span>
              )}
            </div>
            <div className="font-mono text-xs text-textMuted flex items-center gap-2 mt-0.5 flex-wrap">
              <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> {item.daily_hours}h/day</span>
              <span className="text-white/20">|</span>
              <span className="flex items-center gap-1"><IndianRupee className="w-3 h-3" /> ₹{item.monthly_cost}/mo</span>
              <span className="text-white/20">|</span>
              <span className={clsx("text-[10px] px-1.5 py-0.5 rounded border", sourceStyle.text, sourceStyle.border)}>
                {item.energy_source || 'EB'}
              </span>
            </div>
          </div>
        </div>
        <div className="text-right flex items-center gap-3">
          <div>
            <div className="font-mono text-sm text-neon">{item.time_slots?.[0] || 'Flexible'}</div>
            {(item.time_slots?.length || 0) > 1 && (
              <div className="font-mono text-[10px] text-textMuted">+{item.time_slots.length - 1} more</div>
            )}
          </div>
          {isExpanded ? <ChevronUp className="w-4 h-4 text-white/30" /> : <ChevronDown className="w-4 h-4 text-white/30" />}
        </div>
      </div>

      <AnimatePresence>
        {isExpanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="border-t border-white/5 bg-black/20"
          >
            <div className="p-4 space-y-4">
              {/* Time Slots */}
              <div className="flex gap-2 flex-wrap">
                {(item.time_slots || []).map((slot, i) => (
                  <div key={i} className="px-3 py-1 bg-white/5 rounded-lg font-mono text-xs text-white/70">
                    {slot}
                  </div>
                ))}
              </div>

              {/* Stats Grid */}
              <div className="grid grid-cols-3 gap-3">
                <div className="p-3 bg-[#111] rounded-lg">
                  <div className="text-[10px] font-mono text-textMuted">Power</div>
                  <div className="text-sm font-mono text-white">{item.power_watts}W</div>
                </div>
                <div className="p-3 bg-[#111] rounded-lg">
                  <div className="text-[10px] font-mono text-textMuted">Monthly kWh</div>
                  <div className="text-sm font-mono text-white">{item.monthly_units}</div>
                </div>
                <div className="p-3 bg-[#111] rounded-lg">
                  <div className="text-[10px] font-mono text-textMuted">Room</div>
                  <div className="text-sm font-mono text-white">{item.room}</div>
                </div>
              </div>

              {/* AI Reasoning */}
              <div className="bg-[#111] p-4 rounded-lg border border-white/5">
                <div className="flex gap-2 mb-1">
                  <Info className="w-4 h-4 text-neon shrink-0 mt-0.5" />
                  <h5 className="font-syne text-sm text-white font-bold uppercase tracking-wider">AI Reasoning</h5>
                </div>
                <p className="text-sm text-textMuted font-outfit ml-6 leading-relaxed">
                  {item.explanation}
                </p>
              </div>

              {/* Constraint */}
              <div className="bg-[#111] p-4 rounded-lg border border-red-500/10">
                <div className="flex gap-2 mb-1">
                  <AlertTriangle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
                  <h5 className="font-syne text-sm font-bold uppercase tracking-wider text-red-400">Constraint</h5>
                </div>
                <p className="text-sm text-textMuted font-outfit ml-6 leading-relaxed">
                  {item.why_not_more}
                </p>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
