/** Globe legend — bottom-left overlay. */
export default function Legend({ showObserver }) {
  return (
    <div className="glass px-3 py-2 flex flex-col gap-1.5">
      <LegendItem color="bg-[#00e5ff]" label="ISS · future track" />
      <LegendItem color="bg-orange-400" label="ISS · past track" />
      <LegendItem color="border-[#00e5ff] border" label="ISS footprint" circle />
      {showObserver && <LegendItem color="bg-yellow-400" label="Your location" />}
    </div>
  )
}

function LegendItem({ color, label, circle = false }) {
  return (
    <div className="flex items-center gap-2">
      <span
        className={`inline-block w-3 h-3 flex-shrink-0 rounded-sm ${circle ? 'rounded-full bg-transparent' : ''} ${color}`}
      />
      <span className="text-white/35 text-[10px]">{label}</span>
    </div>
  )
}
