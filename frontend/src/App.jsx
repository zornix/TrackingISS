import { useState, useCallback } from 'react'
import Globe from './components/Globe'
import ISSStatus from './components/ISSStatus'
import Legend from './components/Legend'
import LocationInput from './components/LocationInput'
import PassInfo from './components/PassInfo'
import Chat from './Chat'
import SkyDome from './SkyDome'
import { PASS_DAYS_DEFAULT, TRACK_MINUTES_BACK, TRACK_MINUTES_FORWARD } from './constants'
import { useISSPasses } from './hooks/useISSPasses'
import { useISSPosition } from './hooks/useISSPosition'
import { useISSTrack } from './hooks/useISSTrack'
import { useISSVisibility } from './hooks/useISSVisibility'
import { useWindowSize } from './hooks/useWindowSize'

export default function App() {
  const { position, loading: posLoading, error: posError } = useISSPosition()
  const { track } = useISSTrack(TRACK_MINUTES_BACK, TRACK_MINUTES_FORWARD)
  const { width, height } = useWindowSize()

  const [observer, setObserver] = useState(null)   // { lat, lon, name }
  const [passDays, setPassDays] = useState(PASS_DAYS_DEFAULT)
  const [domeTrack, setDomeTrack] = useState(null) // { points, visible } from the agent

  const { visibility } = useISSVisibility(observer)
  const { passes, loading: passesLoading, error: passesError } = useISSPasses(observer, passDays)

  const handleLocationSet = useCallback((loc) => setObserver(loc), [])

  const handleGlobeClick = useCallback(({ lat, lon }) => {
    setObserver({ lat, lon, name: `${lat.toFixed(2)}°, ${lon.toFixed(2)}°` })
  }, [])

  return (
    <div className="relative w-full h-full overflow-hidden bg-black">
      <Globe
        issPosition={position}
        track={track}
        observer={observer}
        onGlobeClick={handleGlobeClick}
        width={width}
        height={height}
      />

      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute top-5 left-5 pointer-events-auto">
          <ISSStatus position={position} loading={posLoading} error={posError} />
        </div>

        <div className="absolute left-5 top-1/2 -translate-y-1/2 pointer-events-auto">
          <SkyDome track={domeTrack?.points} visible={domeTrack?.visible ?? true} />
        </div>

        <div className="absolute bottom-5 left-1/2 -translate-x-1/2 pointer-events-auto">
          <Chat onTrack={setDomeTrack} />
        </div>

        <div className="absolute top-5 right-5 pointer-events-auto">
          <LocationInput
            observer={observer}
            onLocationSet={handleLocationSet}
            visibility={visibility}
          />
        </div>

        {(observer || passesLoading) && (
          <div className="absolute bottom-5 right-5 pointer-events-auto">
            <PassInfo
              passes={passes}
              loading={passesLoading}
              error={passesError}
              days={passDays}
              onDaysChange={setPassDays}
            />
          </div>
        )}

        <div className="absolute bottom-5 left-5 pointer-events-none">
          <Legend showObserver={!!observer} />
        </div>

        {!observer && !posLoading && (
          <div className="absolute bottom-1/4 left-1/2 -translate-x-1/2 pointer-events-none">
            <p className="text-white/20 text-sm text-center">
              Search a city or click the globe to set your location
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
