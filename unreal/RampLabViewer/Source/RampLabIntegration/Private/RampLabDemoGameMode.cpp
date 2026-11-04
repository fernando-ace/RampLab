#include "RampLabDemoGameMode.h"

#include "RampLabSimulationSubsystem.h"
#include "RampLabAirportEnvironment.h"
#include "RampLabIntegration.h"
#include "RampLabWorldActor.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/World.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

ARampLabDemoGameMode::ARampLabDemoGameMode()
{
    DefaultPawnClass = nullptr;
}

void ARampLabDemoGameMode::BeginPlay()
{
    Super::BeginPlay();

    // A Cesium globe routinely exceeds Unreal's conventional world bounds.
    GetWorld()->GetWorldSettings()->bEnableWorldBoundsChecks = false;

    auto* Viewer = GetWorld()->SpawnActor<ARampLabWorldActor>();
    GetWorld()->SpawnActor<ARampLabAirportEnvironment>();
    GetWorld()->SpawnActor<ASkyAtmosphere>();
    if (auto* Sun = GetWorld()->SpawnActor<ADirectionalLight>(FVector::ZeroVector, FRotator(-38.0f, -35.0f, 0.0f))) {
        auto* SunComponent = CastChecked<UDirectionalLightComponent>(Sun->GetLightComponent());
        SunComponent->SetMobility(EComponentMobility::Movable);
        SunComponent->SetIntensity(3.0f);
        SunComponent->SetLightColor(FLinearColor(1.0f, 0.94f, 0.84f));
        SunComponent->SetCastShadows(true);
        SunComponent->SetAtmosphereSunLight(true);
    }
    if (auto* Sky = GetWorld()->SpawnActor<ASkyLight>()) {
        Sky->GetLightComponent()->SetMobility(EComponentMobility::Movable);
        Sky->GetLightComponent()->SetIntensity(0.7f);
        Sky->GetLightComponent()->SetRealTimeCapture(true);
    }
    if (auto* Subsystem = GetGameInstance()->GetSubsystem<URampLabSimulationSubsystem>()) {
        if (const auto* Snapshot = Subsystem->GetSnapshot(); Snapshot != nullptr
            && Snapshot->airport_design.has_value() && Snapshot->airport_design->name == "RampLab Demo Airport") {
            // Keep the synthetic presentation capture at full output resolution
            // while using a modestly reduced internal render scale. The viewer's
            // airport-wide scene is fill-rate sensitive, and 90% preserves the
            // visible material/marking detail at 1280x800 while clearing the
            // reference-capture frame-rate target on the development machine.
            if (auto* ScreenPercentage = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"))) {
                ScreenPercentage->Set(90.0f, ECVF_SetByCode);
                UE_LOG(LogRampLab, Display, TEXT("Synthetic Demo Airport render scale set: screen_percentage=90 output_resolution_preserved=true"));
            }
            if (auto* Haze = GetWorld()->SpawnActor<AExponentialHeightFog>()) {
                auto* Fog = Haze->GetComponent();
                Fog->SetFogDensity(0.001f);
                Fog->SetFogHeightFalloff(0.2f);
                Fog->SetFogInscatteringColor(FLinearColor(0.74f, 0.81f, 0.9f));
                Fog->SetFogMaxOpacity(0.18f);
                Fog->SetStartDistance(60000.0f);
                UE_LOG(LogRampLab, Display, TEXT("Synthetic Demo Airport distance haze enabled: density=0.001 start=600m max_opacity=0.18"));
            }
        }
        if (FParse::Param(FCommandLine::Get(), TEXT("RampLabHideControlPanel")))
            Subsystem->InitializeViewer();
        else
            Subsystem->AttachControlPanel();
    }

    if (auto* Controller = GetWorld()->GetFirstPlayerController()) {
        Controller->SetViewTarget(Viewer);
        Controller->bShowMouseCursor = true;
        Controller->SetInputMode(FInputModeGameAndUI{});
    }
}
