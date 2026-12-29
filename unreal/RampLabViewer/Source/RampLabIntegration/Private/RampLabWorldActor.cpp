#include "RampLabWorldActor.h"

#include "RampLabIntegration.h"
#include "RampLabAirportEnvironment.h"
#include "RampLabAirportPlacement.h"
#include "RampLabSimulationSubsystem.h"
#include "RampLabSensors.h"
#include "airside/integration/visualization.hpp"

#include "Components/SceneComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "ProceduralMeshComponent.h"
#include "RampLabA320Glazing.h"
#include "RampLabA320Waterline.h"
#include "RampLabA320Cockpit.h"
#include "Components/InputComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/GameInstance.h"
#include "Engine/GameEngine.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "DrawDebugHelpers.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Async/Async.h"
#include "Misc/FileHelper.h"
#include "MaterialDomain.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"
#include "UnrealClient.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"

#include <cmath>

namespace {

// The cockpit overlay follows the attributed airframe triangles and moves
// with the visual actor. It has no collision or simulator authority.
void AddA320CockpitGlazing(AStaticMeshActor* Aircraft, UMaterialInterface* Frame,
    UMaterialInterface* Glass)
{
    if (!Aircraft || !Frame || !Glass) return;
    auto* Glazing = NewObject<UProceduralMeshComponent>(Aircraft, TEXT("A320CockpitGlazing"));
    Glazing->SetupAttachment(Aircraft->GetRootComponent());
    Glazing->SetMobility(EComponentMobility::Movable);
    Glazing->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Glazing->SetCastShadow(false);
    const auto AddSection = [Glazing](int32 Section, const auto& Source, UMaterialInterface* Material)
    {
        TArray<FVector> Vertices, Normals;
        TArray<FVector2D> UVs;
        TArray<int32> Triangles;
        for (const auto& Triangle : Source)
        {
            const int32 First = Vertices.Num();
            for (const auto& Vertex : Triangle.Vertices)
            {
                Vertices.Emplace(Vertex.Position[0], Vertex.Position[1], Vertex.Position[2]);
                Normals.Emplace(Vertex.Normal[0], Vertex.Normal[1], Vertex.Normal[2]);
                UVs.Add(FVector2D::ZeroVector);
            }
            int32 B = First + 1, C = First + 2;
            if (FVector::DotProduct(FVector::CrossProduct(Vertices[B]-Vertices[First],
                Vertices[C]-Vertices[First]), Normals[First]) > 0.0) Swap(B, C);
            Triangles.Append({First, B, C});
        }
        Glazing->CreateMeshSection(Section, Vertices, Triangles, Normals, UVs, {}, {}, false);
        Glazing->SetMaterial(Section, Material);
    };
    AddSection(0, RampLabA320CockpitFrame, Frame);
    AddSection(1, RampLabA320CockpitGlass, Glass);
    Aircraft->AddInstanceComponent(Glazing);
    Glazing->RegisterComponent();
}

// The pearl livery's painted waterline follows the original UV surface.
// Its geometry is presentation-only and moves with the aircraft actor.
void AddA320Waterline(AStaticMeshActor* Aircraft, UMaterialInterface* Paint,
    UMaterialInterface* Trim)
{
    if (!Aircraft || !Paint || !Trim) return;
    struct FStripeSection
    {
        TArray<FVector> Vertices, Normals;
        TArray<FVector2D> UVs;
        TArray<int32> Triangles;
        void Add(const FRampLabStripePoint& Point)
        {
            Vertices.Emplace(Point.Position[0], Point.Position[1], Point.Position[2]);
            Normals.Emplace(Point.Normal[0], Point.Normal[1], Point.Normal[2]);
            UVs.Add(FVector2D::ZeroVector);
        }
        void Face(int32 A, int32 B, int32 C)
        {
            if (FVector::DotProduct(FVector::CrossProduct(Vertices[B]-Vertices[A],
                Vertices[C]-Vertices[A]), Normals[A]) > 0.0) Swap(B, C);
            Triangles.Append({A, B, C});
        }
    };
    FStripeSection Sections[2];
    bool bPrevious = false;
    for (const auto& Sample : RampLabA320Waterline)
    {
        if (Sample.Edge[0].Position[0] == 0.0f && Sample.Edge[0].Position[1] == 0.0f)
        {
            bPrevious = false;
            continue;
        }
        for (int32 Band = 0; Band < 2; ++Band)
        {
            auto& Section = Sections[Band];
            const int32 Start = Section.Vertices.Num();
            Section.Add(Sample.Edge[Band*2]);
            Section.Add(Sample.Edge[Band*2+1]);
            if (bPrevious)
            {
                Section.Face(Start-2, Start-1, Start);
                Section.Face(Start, Start-1, Start+1);
            }
        }
        bPrevious = true;
    }
    auto* Stripe = NewObject<UProceduralMeshComponent>(Aircraft, TEXT("A320Waterline"));
    Stripe->SetupAttachment(Aircraft->GetRootComponent());
    Stripe->SetMobility(EComponentMobility::Movable);
    Stripe->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Stripe->SetCastShadow(false);
    for (int32 Band = 0; Band < 2; ++Band)
    {
        const auto& Section = Sections[Band];
        Stripe->CreateMeshSection(Band, Section.Vertices, Section.Triangles,
            Section.Normals, Section.UVs, {}, {}, false);
        Stripe->SetMaterial(Band, Band == 0 ? Paint : Trim);
    }
    Aircraft->AddInstanceComponent(Stripe);
    Stripe->RegisterComponent();
}

// Projected cabin glazing follows the attributed A320 mesh. It is attached
// to the presentation actor and never participates in collision or simulation.
void AddA320CabinGlazing(AStaticMeshActor* Aircraft, UMaterialInterface* RimMaterial,
    UMaterialInterface* GlassMaterial)
{
    if (!Aircraft || !RimMaterial || !GlassMaterial) return;
    constexpr int32 Sides = 24;
    struct FSection
    {
        TArray<FVector> Vertices, Normals;
        TArray<FVector2D> UVs;
        TArray<int32> Triangles;
        void Vertex(FVector Position, FVector Normal)
        {
            Vertices.Add(Position);
            Normals.Add(Normal);
            UVs.Add(FVector2D::ZeroVector);
        }
        void Triangle(int32 A, int32 B, int32 C, FVector Normal)
        {
            if (FVector::DotProduct(FVector::CrossProduct(Vertices[B]-Vertices[A],
                Vertices[C]-Vertices[A]), Normal) > 0.0) Swap(B, C);
            Triangles.Append({A, B, C});
        }
    };
    FSection Rim, Glass;
    const auto ReadVector = [](const float* V) { return FVector(V[0], V[1], V[2]); };
    for (const auto& Window : RampLabA320CabinWindows)
    {
        const FVector Center = ReadVector(Window.Center);
        const FVector Horizontal = ReadVector(Window.Horizontal);
        const FVector Vertical = ReadVector(Window.Vertical);
        const FVector Normal = ReadVector(Window.Normal).GetSafeNormal();
        const int32 RimStart = Rim.Vertices.Num();
        const int32 GlassStart = Glass.Vertices.Num();
        Glass.Vertex(Center + Normal * 0.35, Normal);
        for (int32 Side = 0; Side < Sides; ++Side)
        {
            const double Angle = 2.0 * UE_PI * Side / Sides;
            const double C = FMath::Cos(Angle), S = FMath::Sin(Angle);
            // A rounded rectangle gives the windows their aircraft glazing profile.
            const double X = FMath::Sign(C) * FMath::Pow(FMath::Abs(C), 0.55);
            const double Y = FMath::Sign(S) * FMath::Pow(FMath::Abs(S), 0.55);
            const FVector Offset = Horizontal * X + Vertical * Y;
            Rim.Vertex(Center + Offset, Normal);
            Rim.Vertex(Center + Offset * 0.82 + Normal * 0.15, Normal);
            Glass.Vertex(Center + Offset * 0.82 + Normal * 0.15, Normal);
        }
        for (int32 Side = 0; Side < Sides; ++Side)
        {
            const int32 Next = (Side + 1) % Sides;
            const int32 A = RimStart + Side*2, B = RimStart + Next*2;
            Rim.Triangle(A, B, A+1, Normal);
            Rim.Triangle(A+1, B, B+1, Normal);
            Glass.Triangle(GlassStart, GlassStart+1+Side, GlassStart+1+Next, Normal);
        }
    }
    auto* Glazing = NewObject<UProceduralMeshComponent>(Aircraft, TEXT("A320CabinGlazing"));
    Glazing->SetupAttachment(Aircraft->GetRootComponent());
    Glazing->SetMobility(EComponentMobility::Movable);
    Glazing->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Glazing->SetCastShadow(false);
    Glazing->CreateMeshSection(0, Rim.Vertices, Rim.Triangles, Rim.Normals, Rim.UVs, {}, {}, false);
    Glazing->CreateMeshSection(1, Glass.Vertices, Glass.Triangles, Glass.Normals, Glass.UVs, {}, {}, false);
    Glazing->SetMaterial(0, RimMaterial);
    Glazing->SetMaterial(1, GlassMaterial);
    Aircraft->AddInstanceComponent(Glazing);
    Glazing->RegisterComponent();
}

const airside::ServiceTaskSnapshot* FindActiveAssignedService(
    const airside::SimulationSnapshot& Snapshot, airside::AircraftId AircraftId,
    std::optional<airside::ServiceType> RequiredType = std::nullopt,
    std::optional<airside::VehicleId> RequiredVehicle = std::nullopt)
{
    const auto Turnaround = std::ranges::find(Snapshot.turnarounds, AircraftId,
        &airside::TurnaroundSnapshot::aircraft);
    if (Turnaround == Snapshot.turnarounds.end()) return nullptr;
    const auto Service = std::ranges::find_if(Turnaround->tasks, [&](const auto& Task) {
        return Task.assigned_vehicle && Task.started_at && !Task.completed_at
            && (!RequiredType || Task.type == *RequiredType)
            && (!RequiredVehicle || *Task.assigned_vehicle == *RequiredVehicle);
    });
    return Service == Turnaround->tasks.end() ? nullptr : &*Service;
}

const airside::ServiceTaskSnapshot* FindAssignedService(
    const airside::SimulationSnapshot& Snapshot, airside::AircraftId AircraftId,
    std::optional<airside::ServiceType> RequiredType = std::nullopt)
{
    const auto Turnaround = std::ranges::find(Snapshot.turnarounds, AircraftId,
        &airside::TurnaroundSnapshot::aircraft);
    if (Turnaround == Snapshot.turnarounds.end()) return nullptr;
    const auto Service = std::ranges::find_if(Turnaround->tasks, [&](const auto& Task) {
        return Task.assigned_vehicle && !Task.completed_at
            && (!RequiredType || Task.type == *RequiredType);
    });
    return Service == Turnaround->tasks.end() ? nullptr : &*Service;
}

const airside::RoadNodeSnapshot* FindNode(const airside::SimulationSnapshot& Snapshot, airside::NodeId Id)
{
    const auto Match = std::ranges::find(Snapshot.road_nodes, Id, &airside::RoadNodeSnapshot::id);
    return Match == Snapshot.road_nodes.end() ? nullptr : &*Match;
}

FString VehicleStateText(airside::VehicleState State)
{
    switch (State) {
    case airside::VehicleState::Idle: return TEXT("Idle");
    case airside::VehicleState::Assigned: return TEXT("Assigned");
    case airside::VehicleState::TravelingToAircraft: return TEXT("Traveling");
    case airside::VehicleState::Servicing: return TEXT("Servicing");
    case airside::VehicleState::ReturningToDepot: return TEXT("Returning");
    }
    return TEXT("Unknown");
}

FString AircraftStateText(airside::AircraftState State)
{
    switch (State) {
    case airside::AircraftState::Scheduled: return TEXT("Scheduled");
    case airside::AircraftState::Arriving: return TEXT("Arriving");
    case airside::AircraftState::AtGate: return TEXT("At Gate");
    case airside::AircraftState::WaitingForServices: return TEXT("Waiting for Services");
    case airside::AircraftState::ReadyForPushback: return TEXT("Ready");
    case airside::AircraftState::Departed: return TEXT("Departed");
    }
    return TEXT("Unknown");
}

bool IsDemoAirport(const URampLabSimulationSubsystem* Subsystem)
{
    const auto* Snapshot = Subsystem == nullptr ? nullptr : Subsystem->GetSnapshot();
    return Snapshot != nullptr && Snapshot->airport_design.has_value()
        && Snapshot->airport_design->name == "RampLab Demo Airport";
}

bool SampleBaggageTrailPose(const TArray<FVector>& Trail, float DistanceBehindCm,
    FVector& OutPosition, float& OutYawDegrees)
{
    if (Trail.Num() < 2 || DistanceBehindCm < 0.0f) return false;

    float RemainingDistance = DistanceBehindCm;
    for (int32 NewerIndex = Trail.Num() - 1; NewerIndex > 0; --NewerIndex) {
        const FVector& Newer = Trail[NewerIndex];
        const FVector& Older = Trail[NewerIndex - 1];
        const FVector Segment = (Newer - Older).GetSafeNormal2D();
        const float SegmentLength = FVector::Dist2D(Newer, Older);
        if (SegmentLength < 0.1f) continue;
        if (RemainingDistance <= SegmentLength) {
            OutPosition = FMath::Lerp(Newer, Older, RemainingDistance / SegmentLength);
            OutYawDegrees = FMath::RadiansToDegrees(FMath::Atan2(Segment.Y, Segment.X));
            return true;
        }
        RemainingDistance -= SegmentLength;
    }
    return false;
}

}  // namespace

ARampLabWorldActor::ARampLabWorldActor()
{
    PrimaryActorTick.bCanEverTick = true;
    bFindCameraComponentWhenViewTarget = true;
    SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    RootComponent = SceneRoot;
    CameraComponent = CreateDefaultSubobject<UCameraComponent>(TEXT("OverviewCamera"));
    CameraComponent->SetupAttachment(SceneRoot);
    CameraComponent->SetProjectionMode(ECameraProjectionMode::Perspective);
    CameraComponent->SetFieldOfView(48.0f);
    CameraComponent->PostProcessBlendWeight = 1.0f;
    // Preserve fine aircraft and GSE detail in the fixed high-speed replay
    // cameras. Unreal's default object/camera motion blur smears these meshes
    // when the deterministic viewer follows simulator-authored movement.
    CameraComponent->PostProcessSettings.bOverride_MotionBlurAmount = true;
    CameraComponent->PostProcessSettings.MotionBlurAmount = 0.0f;
    CameraComponent->PostProcessSettings.bOverride_AutoExposureMinBrightness = true;
    CameraComponent->PostProcessSettings.bOverride_AutoExposureMaxBrightness = true;
    CameraComponent->PostProcessSettings.AutoExposureMinBrightness = 1.0f;
    CameraComponent->PostProcessSettings.AutoExposureMaxBrightness = 1.0f;

    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
    CubeMesh = Cube.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
    CylinderMesh = Cylinder.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cone(TEXT("/Engine/BasicShapes/Cone.Cone"));
    ConeMesh = Cone.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    SphereMesh = Sphere.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> RegionalJet(TEXT("/Game/Goal53/Aircraft/SM_CC0NarrowBodyAirliner.SM_CC0NarrowBodyAirliner"));
    RegionalAircraftMesh = RegionalJet.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> AmvlabA320(TEXT("/Game/Goal53/Aircraft/SM_AmvlabA320WithCC0Gear.SM_AmvlabA320WithCC0Gear"));
    AmvlabA320WithCc0GearMesh = AmvlabA320.Object;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> ContactMaterial(
        TEXT("/Game/Goal53/Aircraft/Contact/M_A320TireContact.M_A320TireContact"));
    AircraftContactMaterial = ContactMaterial.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> TwinTurboprop(
        TEXT("/Game/Goal53/Aircraft/SM_CC0TwinTurbopropCommuter.SM_CC0TwinTurbopropCommuter"));
    Cc0TwinTurbopropCommuterMesh = TwinTurboprop.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> RegionalJetAirliner(
        TEXT("/Game/Goal53/Aircraft/SM_CC0RegionalJetAirliner.SM_CC0RegionalJetAirliner"));
    Cc0RegionalJetAirlinerMesh = RegionalJetAirliner.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> MidsizeBusinessJet(
        TEXT("/Game/Goal53/Aircraft/SM_CC0MidsizeBusinessJet.SM_CC0MidsizeBusinessJet"));
    Cc0MidsizeBusinessJetMesh = MidsizeBusinessJet.Object;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> AircraftLiveryAmber(
        TEXT("/Game/Goal53/Aircraft/M_AmvlabA320Livery_Amber.M_AmvlabA320Livery_Amber"));
    AircraftLiveryAmberMaterial = AircraftLiveryAmber.Object;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> AircraftLiveryForest(
        TEXT("/Game/Goal53/Aircraft/M_AmvlabA320Livery_Forest.M_AmvlabA320Livery_Forest"));
    AircraftLiveryForestMaterial = AircraftLiveryForest.Object;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> AircraftLiverySlate(
        TEXT("/Game/Goal53/Aircraft/M_AmvlabA320Livery_Slate.M_AmvlabA320Livery_Slate"));
    AircraftLiverySlateMaterial = AircraftLiverySlate.Object;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> AircraftLiveryPearl(
        TEXT("/Game/Goal53/Aircraft/M_AmvlabA320Livery_SweptTail.M_AmvlabA320Livery_SweptTail"));
    AircraftLiveryPearlMaterial = AircraftLiveryPearl.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> FuelTruck(TEXT("/Game/Goal53/GSE/SM_RampLabFuelServiceTruck.SM_RampLabFuelServiceTruck"));
    FuelServiceVehicleMesh = FuelTruck.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> BaggageTractor(
        TEXT("/Game/Goal53/GSE/SM_RampLabBaggageTractor_Variant1.SM_RampLabBaggageTractor_Variant1"));
    BaggageServiceVehicleMesh = BaggageTractor.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> PushbackTractor(
        TEXT("/Game/Goal53/GSE/SM_RampLabPushbackTractor.SM_RampLabPushbackTractor"));
    PushbackServiceVehicleMesh = PushbackTractor.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> BaggageCart(TEXT("/Game/Goal53/GSE/SM_RampLabBaggageTrailer.SM_RampLabBaggageTrailer"));
    BaggageCartMesh = BaggageCart.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> BaggageCartVariant1(
        TEXT("/Game/Goal53/GSE/SM_RampLabBaggageTrailer_Variant1.SM_RampLabBaggageTrailer_Variant1"));
    BaggageCartVariant1Mesh = BaggageCartVariant1.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> BaggageCartVariant2(
        TEXT("/Game/Goal53/GSE/SM_RampLabBaggageTrailer_Variant2.SM_RampLabBaggageTrailer_Variant2"));
    BaggageCartVariant2Mesh = BaggageCartVariant2.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> BaggageCartVariant3(
        TEXT("/Game/Goal53/GSE/SM_RampLabBaggageTrailer_Variant3.SM_RampLabBaggageTrailer_Variant3"));
    BaggageCartVariant3Mesh = BaggageCartVariant3.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> TevyTractor(
        TEXT("/Game/Goal53/GSE/SM_TevyBaggageTractor.SM_TevyBaggageTractor"));
    TevyBaggageTractorMesh = TevyTractor.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> TevyCart1(
        TEXT("/Game/Goal53/GSE/SM_TevyBaggageCart1.SM_TevyBaggageCart1"));
    TevyBaggageCart1Mesh = TevyCart1.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> TevyCart2(
        TEXT("/Game/Goal53/GSE/SM_TevyBaggageCart2.SM_TevyBaggageCart2"));
    TevyBaggageCart2Mesh = TevyCart2.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> TevyCart3(
        TEXT("/Game/Goal53/GSE/SM_TevyBaggageCart3.SM_TevyBaggageCart3"));
    TevyBaggageCart3Mesh = TevyCart3.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> TevyTractorWheelLeft(
        TEXT("/Game/Goal53/GSE/SM_TevyTractorWheelLeft.SM_TevyTractorWheelLeft"));
    TevyTractorWheelLeftMesh = TevyTractorWheelLeft.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> TevyTractorWheelRight(
        TEXT("/Game/Goal53/GSE/SM_TevyTractorWheelRight.SM_TevyTractorWheelRight"));
    TevyTractorWheelRightMesh = TevyTractorWheelRight.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> TevyCartWheelLeft(
        TEXT("/Game/Goal53/GSE/SM_TevyCartWheelLeft.SM_TevyCartWheelLeft"));
    TevyCartWheelLeftMesh = TevyCartWheelLeft.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> TevyCartWheelRight(
        TEXT("/Game/Goal53/GSE/SM_TevyCartWheelRight.SM_TevyCartWheelRight"));
    TevyCartWheelRightMesh = TevyCartWheelRight.Object;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> BasicMaterial(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
    BaseMaterial = BasicMaterial.Object;
}

void ARampLabWorldActor::BeginPlay()
{
#if !UE_BUILD_SHIPPING
    bCameraHoldCheck = FParse::Param(FCommandLine::Get(), TEXT("RampLabCameraHoldCheck"));
#endif
    Super::BeginPlay();
    Placement = FRampLabAirportPlacement::Load();
    FParse::Value(FCommandLine::Get(), TEXT("RampLabPerformanceReceipt="), PerformanceReceiptPath);
    FParse::Value(FCommandLine::Get(), TEXT("RampLabFollowVehicleId="), FollowVehicleIdOverride);
    FParse::Value(FCommandLine::Get(), TEXT("RampLabFollowVehicleDistanceCm="), FollowVehicleDistanceOverrideCm);
    if (!FMath::IsFinite(FollowVehicleDistanceOverrideCm)
        || FollowVehicleDistanceOverrideCm < 1500.0f
        || FollowVehicleDistanceOverrideCm > 260000.0f) {
        FollowVehicleDistanceOverrideCm = 0.0f;
    }
    RoadOpenMaterial = CreateMaterial(FLinearColor(0.015f, 0.020f, 0.024f));
    RoadClosedMaterial = CreateMaterial(FLinearColor(0.36f, 0.008f, 0.004f));
    ActiveRouteMaterial = CreateMaterial(FLinearColor(0.008f, 0.18f, 0.34f));
    AircraftRouteMaterial = CreateMaterial(FLinearColor(0.95f, 0.62f, 0.08f));
    GroundVehicleRouteMaterial = CreateMaterial(FLinearColor(0.08f, 0.58f, 0.84f));
    SharedRouteMaterial = CreateMaterial(FLinearColor(0.83f, 0.86f, 0.80f));
    RunwayCrossingRouteMaterial = CreateMaterial(FLinearColor(0.96f, 0.20f, 0.08f));
    GateOpenMaterial = CreateMaterial(FLinearColor(0.010f, 0.13f, 0.045f));
    GateOccupiedMaterial = CreateMaterial(FLinearColor(0.34f, 0.16f, 0.008f));
    AutonomyMaterial = CreateMaterial(FLinearColor(0.92f, 0.37f, 0.035f));
    GnssMaterial = CreateMaterial(FLinearColor(0.02f, 0.76f, 0.94f));
    ObstacleMaterial = CreateMaterial(FLinearColor(0.62f, 0.045f, 0.025f));
    AircraftMaterial = CreateMaterial(FLinearColor(0.82f, 0.85f, 0.86f));
    AircraftEngineMaterial = CreateMaterial(FLinearColor(0.20f, 0.24f, 0.27f));
    AircraftGearMaterial = CreateMaterial(FLinearColor(0.022f, 0.025f, 0.026f));
    AircraftGlassMaterial = CreateMaterial(FLinearColor(0.018f, 0.075f, 0.105f));
    AircraftCockpitFrameMaterial = CreateMaterial(FLinearColor(0.018f, 0.025f, 0.029f));
    AircraftAccentMaterial = CreateMaterial(FLinearColor(0.035f, 0.22f, 0.34f));
    AircraftAccentVariants = {
        AircraftAccentMaterial,
        CreateMaterial(FLinearColor(0.32f, 0.11f, 0.045f)),
        CreateMaterial(FLinearColor(0.09f, 0.24f, 0.16f)),
        CreateMaterial(FLinearColor(0.18f, 0.26f, 0.33f)),
    };
    AircraftShellVariants = {
        CreateMaterial(FLinearColor(0.70f, 0.82f, 0.94f)),
        CreateMaterial(FLinearColor(0.94f, 0.76f, 0.66f)),
        CreateMaterial(FLinearColor(0.68f, 0.86f, 0.73f)),
        CreateMaterial(FLinearColor(0.68f, 0.77f, 0.88f)),
    };
    FuelMaterial = CreateMaterial(FLinearColor(0.62f, 0.12f, 0.012f));
    FuelHoseMaterial = CreateMaterial(FLinearColor(0.070f, 0.063f, 0.048f));
    BaggageMaterial = CreateMaterial(FLinearColor(0.005f, 0.16f, 0.30f));
    bCaptureRun = FParse::Param(FCommandLine::Get(), TEXT("RampLabCapture"));
    bFixedCameraPresentation = FParse::Param(FCommandLine::Get(), TEXT("RampLabFixedCamera"));
    bDebugVisualization = FParse::Param(FCommandLine::Get(), TEXT("RampLabDebug"));
    int32 RequestedVideoCaptureFps = 0;
    float RequestedVideoCaptureDelaySeconds = 0.0f;
    FParse::Value(FCommandLine::Get(), TEXT("RampLabVideoCaptureDir="), VideoCaptureDirectory);
    FParse::Value(FCommandLine::Get(), TEXT("RampLabVideoCaptureFps="), RequestedVideoCaptureFps);
    FParse::Value(FCommandLine::Get(), TEXT("RampLabVideoCaptureFrames="), VideoCaptureTargetFrames);
    FParse::Value(FCommandLine::Get(), TEXT("RampLabVideoCaptureDelaySeconds="), RequestedVideoCaptureDelaySeconds);
    if (!VideoCaptureDirectory.IsEmpty() || RequestedVideoCaptureFps != 0 || VideoCaptureTargetFrames != 0) {
        if (VideoCaptureDirectory.IsEmpty() || RequestedVideoCaptureFps < 1 || RequestedVideoCaptureFps > 60
            || VideoCaptureTargetFrames < 1 || VideoCaptureTargetFrames > 5400
            || !FMath::IsFinite(RequestedVideoCaptureDelaySeconds)
            || RequestedVideoCaptureDelaySeconds < 0.0f || RequestedVideoCaptureDelaySeconds > 30.0f) {
            UE_LOG(LogRampLab, Error,
                TEXT("Rejected invalid packaged video capture request: directory='%s' fps=%d frames=%d"),
                *VideoCaptureDirectory, RequestedVideoCaptureFps, VideoCaptureTargetFrames);
            VideoCaptureDirectory.Reset();
            VideoCaptureTargetFrames = 0;
        } else {
            FPaths::NormalizeDirectoryName(VideoCaptureDirectory);
            VideoCaptureFps = RequestedVideoCaptureFps;
            VideoCaptureDelaySeconds = RequestedVideoCaptureDelaySeconds;
            IFileManager::Get().MakeDirectory(*VideoCaptureDirectory, true);
            const FString FirstChunkFilename = FPaths::Combine(VideoCaptureDirectory, TEXT("chunk_0000.bgra"));
            if (IFileManager::Get().FileExists(*FirstChunkFilename)) {
                VideoCaptureDirectory.Reset();
                VideoCaptureTargetFrames = 0;
            } else {
                VideoCaptureWritesInFlight = MakeShared<FThreadSafeCounter, ESPMode::ThreadSafe>();
                VideoCaptureWriteErrors = MakeShared<FThreadSafeCounter, ESPMode::ThreadSafe>();
                bVideoCaptureEnabled = true;
            }
            UE_LOG(LogRampLab, Display,
                TEXT("Packaged async viewport frame capture %s: directory='%s' fps=%d target_frames=%d simulator authority unchanged"),
                bVideoCaptureEnabled ? TEXT("enabled") : TEXT("unavailable"),
                *VideoCaptureDirectory, VideoCaptureFps, VideoCaptureTargetFrames);
        }
    }
    auto* Subsystem = GetGameInstance()->GetSubsystem<URampLabSimulationSubsystem>();
    const bool bDemoAirport = IsDemoAirport(Subsystem);
    FString RequestedCameraPreset;
    const bool bHasRequestedCameraPreset = FParse::Value(FCommandLine::Get(), TEXT("RampLabCameraPreset="), RequestedCameraPreset)
        && !RequestedCameraPreset.IsEmpty();
    RequestedCameraPreset.ReplaceInline(TEXT("_"), TEXT(" "));
    const bool bInternshipShowcase = bDemoAirport && Subsystem != nullptr
        && Subsystem->GetScenarioName().Equals(TEXT("internship_showcase"), ESearchCase::IgnoreCase);
    const bool bInternshipLiveDemo = bDemoAirport && Subsystem != nullptr
        && Subsystem->GetScenarioName().Equals(TEXT("internship_live_demo"), ESearchCase::IgnoreCase);
    const bool bCinematicShowcase = bDemoAirport && Subsystem != nullptr
        && Subsystem->GetScenarioName().Equals(TEXT("internship_cinematic_showcase"), ESearchCase::IgnoreCase);
    const FString InitialCameraPreset = bHasRequestedCameraPreset
        ? RequestedCameraPreset : (bInternshipLiveDemo ? TEXT("CEO Hero") : ((bInternshipShowcase || bCinematicShowcase)
            ? TEXT("CEO Establishing") : (bDemoAirport ? TEXT("Airport Overview") : TEXT("KAUO Overview"))));
    if (bHasRequestedCameraPreset && Subsystem != nullptr)
        Subsystem->SetCameraPreset(InitialCameraPreset);
    ApplyCameraPreset(InitialCameraPreset);
    if (auto* Controller = GetWorld()->GetFirstPlayerController()) {
        EnableInput(Controller);
        if (InputComponent != nullptr)
            InputComponent->BindKey(EKeys::F3, IE_Pressed, this, &ARampLabWorldActor::ToggleDebugVisualization);
    }
}

void ARampLabWorldActor::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    if (VideoFrameGrabber) {
        VideoFrameGrabber->StopCapturingFrames();
        VideoFrameGrabber->Shutdown();
        VideoFrameGrabber.Reset();
    }
    Super::EndPlay(EndPlayReason);
}

void ARampLabWorldActor::ToggleDebugVisualization()
{
    bDebugVisualization = !bDebugVisualization;
    ClearTopology();
    bTopologyBuilt = false;
    UE_LOG(LogRampLab, Display, TEXT("Visualization mode: %s (F3 toggles)"),
        bDebugVisualization ? TEXT("DEBUG") : TEXT("PRESENTATION"));
}

void ARampLabWorldActor::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    RuntimeWallSeconds += DeltaSeconds;
    ++RuntimeFrames;
    MaximumFrameDeltaSeconds = FMath::Max(MaximumFrameDeltaSeconds, DeltaSeconds);
    if (DeltaSeconds > 0.5f) ++StreamingStallFrames;
    UpdateCamera(DeltaSeconds);
    if (auto* Controller = GetWorld()->GetFirstPlayerController();
        Controller != nullptr && Controller->GetViewTarget() != this) {
        Controller->SetViewTarget(this);
    }
    const auto* GameInstance = GetGameInstance();
    auto* Subsystem = GameInstance == nullptr ? nullptr : GameInstance->GetSubsystem<URampLabSimulationSubsystem>();
    const auto* Snapshot = Subsystem == nullptr ? nullptr : Subsystem->GetSnapshot();
    if (Snapshot == nullptr) return;
    if (RuntimeWallSeconds >= NextPerformanceReportSeconds) {
        const double ApproximateFps = RuntimeWallSeconds > 0.0 ? static_cast<double>(RuntimeFrames) / RuntimeWallSeconds : 0.0;
        FString CesiumState(TEXT("not initialized"));
        for (TActorIterator<ARampLabAirportEnvironment> It(GetWorld()); It; ++It) {
            CesiumState = It->GetCesiumStatus();
            break;
        }
        UE_LOG(LogRampLab, Display,
            TEXT("Goal29 runtime telemetry: approximate_fps=%.1f synchronized_aircraft=%d synchronized_vehicles=%d total_entities=%d mirror_rate_hz=10 cesium_status=\"%s\" frames_over_500ms=%u maximum_frame_delta_seconds=%.3f"),
            ApproximateFps, static_cast<int32>(Snapshot->aircraft.size()), static_cast<int32>(Snapshot->vehicles.size()),
            static_cast<int32>(Snapshot->aircraft.size() + Snapshot->vehicles.size()), *CesiumState,
            StreamingStallFrames, MaximumFrameDeltaSeconds);
        // Shipping builds can omit UE_LOG. An explicit capture path provides
        // the same cumulative measurements without enabling runtime logging.
        if (!PerformanceReceiptPath.IsEmpty()) {
            const FString Sample = FString::Printf(TEXT("%.3f\t%.3f\t%u\t%.6f\t%s\n"),
                RuntimeWallSeconds, ApproximateFps, StreamingStallFrames,
                MaximumFrameDeltaSeconds, *AppliedCameraPreset);
            FFileHelper::SaveStringToFile(Sample, *PerformanceReceiptPath,
                FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
        }
        NextPerformanceReportSeconds += 10.0;
    }
    if (BuiltScenario != Subsystem->GetScenarioName()) {
        ClearTopology();
        BuiltScenario = Subsystem->GetScenarioName();
        bTopologyBuilt = false;
        bPerformanceReported = false;
    }
    if (!bTopologyBuilt) BuildTopology(*Snapshot);
    if (Subsystem->IsAutonomyMode()) {
        if(Subsystem->IsFleetMode()) ReconcileFleet(Subsystem->GetFleetSnapshots());
        else {
            const auto* Autonomy = Subsystem->GetAutonomySnapshot();
            if (Autonomy == nullptr) return;
            if (!bAutonomyTopologyBuilt) BuildAutonomyTopology(*Autonomy);
            ReconcileAutonomy(*Autonomy);
        }
    } else {
        bAutonomyTopologyBuilt = false;
        AutonomyTrail.Reset();
        Reconcile(*Snapshot, DeltaSeconds);
    }
#if !UE_BUILD_SHIPPING
    // Exercise the same camera state changes as the presenter controls while
    // the real demo director and simulator continue ticking.
    if (bCameraHoldCheck && Subsystem->IsDemoMode()) {
        const int64 Time = Subsystem->GetPlaybackTime().count();
        if (CameraHoldCheckStage == 0 && Time >= 10) {
            Subsystem->SetManualCameraPreset(TEXT("Gate A2"));
            CameraHoldCheckStage = 1;
        } else if (CameraHoldCheckStage == 1 && Time >= 180) {
            bCameraHoldCheckPassed = Subsystem->HasManualCameraOverride()
                && AppliedCameraPreset == TEXT("Gate A2");
            Subsystem->ResumeCameraDirector();
            CameraHoldCheckStage = 2;
        } else if (CameraHoldCheckStage == 2) {
            bCameraHoldCheckPassed = bCameraHoldCheckPassed && !Subsystem->HasManualCameraOverride()
                && AppliedCameraPreset != TEXT("Gate A2");
            UE_LOG(LogRampLab, Display, TEXT("Presenter camera hold check: %s"),
                bCameraHoldCheckPassed ? TEXT("PASSED") : TEXT("FAILED"));
            bCameraHoldCheck = false;
            FPlatformMisc::RequestExit(false);
        }
    }
#endif
    if (Subsystem->IsDemoMode() && !bCaptureRun && !bFixedCameraPresentation
        && !Subsystem->HasManualCameraOverride()) {
        const int64 Time = Subsystem->GetPlaybackTime().count();
        int32 DesiredStage = 0;
        FString DesiredPreset(TEXT("Overview"));
        const bool bBaggageWorkAssigned = std::ranges::any_of(Snapshot->aircraft, [&](const auto& Aircraft) {
            return FindAssignedService(*Snapshot, Aircraft.id, airside::ServiceType::Baggage) != nullptr
                || FindAssignedService(*Snapshot, Aircraft.id, airside::ServiceType::BaggageLoad) != nullptr;
        });
        const auto PrimaryBaggageAircraft = std::ranges::find(Snapshot->aircraft, std::string("AX101"),
            &airside::AircraftSnapshot::flight_number);
        const bool bPrimaryBaggageServiceActive = PrimaryBaggageAircraft != Snapshot->aircraft.end()
            && (FindActiveAssignedService(*Snapshot, PrimaryBaggageAircraft->id, airside::ServiceType::Baggage) != nullptr
                || FindActiveAssignedService(*Snapshot, PrimaryBaggageAircraft->id, airside::ServiceType::BaggageLoad) != nullptr);
        if (bBaggageWorkAssigned) LastDemoBaggageWorkSimulationSecond = Time;
        const bool bBaggageChapterActive = bBaggageWorkAssigned
            || (LastDemoBaggageWorkSimulationSecond >= 0
                && Time - LastDemoBaggageWorkSimulationSecond <= 300);
        const bool bTaxiChapterActive = std::ranges::any_of(Snapshot->aircraft, [](const auto& Aircraft) {
            return Aircraft.surface_state == "Taxiing" || Aircraft.surface_state == "TaxiingToGate"
                || Aircraft.surface_state == "WaitingForRunway" || Aircraft.surface_state == "RunwayOccupied";
        });
        if (Subsystem->GetScenarioName().Equals(TEXT("baseline"), ESearchCase::IgnoreCase)) {
            if (Time >= 3000) { DesiredStage = 4; DesiredPreset = TEXT("Ramp"); }
            else if (Time >= 840) { DesiredStage = 3; DesiredPreset = TEXT("Service Roads"); }
            else if (Time >= 300) { DesiredStage = 2; DesiredPreset = TEXT("Service Roads"); }
            else if (Time >= 180) { DesiredStage = 1; DesiredPreset = TEXT("Ramp"); }
        } else if (Subsystem->GetScenarioName().Equals(TEXT("high_capacity"), ESearchCase::IgnoreCase)) {
            DesiredStage = 5;
            DesiredPreset = TEXT("Overview");
        } else if (Subsystem->GetScenarioName().Equals(TEXT("internship_live_demo"), ESearchCase::IgnoreCase)) {
            // Follow actual snapshot activity so the short employer demo shows
            // the outage/reassignment while the assigned baggage vehicle is
            // moving, instead of cutting to a service camera after the work is
            // already over. Camera selection only; simulation state owns all
            // operations and transforms.
            if (Time < 40 && !bBaggageWorkAssigned && !bTaxiChapterActive) {
                // Open on a live aircraft and its service context. The wide
                // establishing view points landside at this scenario's start.
                DesiredStage = 0; DesiredPreset = TEXT("CEO Hero");
            }
            else if (Time >= 850) { DesiredStage = 4; DesiredPreset = TEXT("CEO Hero"); }
            else if (Time >= 650) { DesiredStage = 3; DesiredPreset = TEXT("Demo Taxi Follow"); }
            else if (bTaxiChapterActive && !bBaggageWorkAssigned) {
                DesiredStage = 2; DesiredPreset = TEXT("Demo Taxi Follow");
            } else if (bBaggageWorkAssigned) {
                DesiredStage = 1; DesiredPreset = TEXT("Demo Baggage Follow");
            } else if (Time < 75) { DesiredStage = 0; DesiredPreset = TEXT("CEO Hero"); }
            else { DesiredStage = 5; DesiredPreset = TEXT("CEO Hero"); }
        } else if (Subsystem->GetScenarioName().Equals(TEXT("internship_showcase"), ESearchCase::IgnoreCase)
            || Subsystem->GetScenarioName().Equals(TEXT("internship_cinematic_showcase"), ESearchCase::IgnoreCase)) {
            const bool bCinematicShowcase = Subsystem->GetScenarioName().Equals(
                TEXT("internship_cinematic_showcase"), ESearchCase::IgnoreCase);
            const bool bAdditionalArrival = bCinematicShowcase && std::ranges::any_of(
                Snapshot->aircraft, [](const auto& Aircraft) {
                    return (Aircraft.flight_number == "DEMO202" || Aircraft.flight_number == "DEMO303")
                        && (Aircraft.surface_state == "TaxiingToGate" || Aircraft.surface_state == "RunwayOccupied");
                });
            if (bAdditionalArrival && !bPrimaryBaggageServiceActive) {
                DesiredStage = 12; DesiredPreset = TEXT("Demo Taxi Follow");
            } else if (bCinematicShowcase && Time >= 3600 && bTaxiChapterActive) {
                DesiredStage = 13; DesiredPreset = TEXT("Demo Taxi Follow");
            } else if (bCinematicShowcase && Time >= 3600 && bBaggageWorkAssigned) {
                DesiredStage = 14; DesiredPreset = TEXT("Demo Baggage Follow");
            } else if (bCinematicShowcase && Time >= 3600 && Time < 4700) {
                DesiredStage = 15; DesiredPreset = TEXT("CEO Hero");
            } else if (Time >= 3600 && !bTaxiChapterActive) {
                DesiredStage = 11; DesiredPreset = TEXT("CEO Establishing");
            } else if (Time >= 3000 && !bTaxiChapterActive) {
                // Keep an aircraft-centered composition through the gap after
                // earlier departures. The prior establishing cut left several
                // seconds of empty apron before the final taxi began.
                DesiredStage = 6; DesiredPreset = TEXT("Demo Stand Follow");
            } else if (Time >= 3000 && bTaxiChapterActive) {
                DesiredStage = 9; DesiredPreset = TEXT("Demo Taxi Follow");
            }
            else if (bPrimaryBaggageServiceActive) {
                // Keep the paired aircraft/service composition through the
                // simulator's full active task, and dynamically follow the
                // assigned vehicle alongside its aircraft. Both camera targets
                // come from the authoritative snapshot; this remains a
                // presentation-only choice.
                DesiredStage = 7; DesiredPreset = TEXT("Demo Baggage Follow");
            }
            else if (Time >= 2480) { DesiredStage = 9; DesiredPreset = TEXT("Demo Taxi Follow"); }
            // Enter the paired service composition only when the simulator
            // reports AX101's baggage task active. During the long depot-to-stand
            // approach, retain the wider airport view instead of tracking a
            // tiny tractor across empty terrain. This is a camera cut only.
            else if (Time >= 2300) { DesiredStage = 8; DesiredPreset = TEXT("CEO Hero"); }
            else if (Time >= 1800) {
                // Keep the aircraft legible through the recovery-to-departure
                // interval instead of leaving a long, empty establishing view.
                DesiredStage = 8; DesiredPreset = TEXT("CEO Hero");
            } else if (Time >= 1300 && bBaggageChapterActive) {
                // Follow the primary aircraft while the assigned baggage
                // resource is still on its long approach. The wide establishing
                // shot has already opened the video; holding it here repeats a
                // static composition and hides the turnaround story.
                DesiredStage = 8; DesiredPreset = TEXT("CEO Hero");
            }
            // A short simulator-time hold prevents a camera cut for every gap
            // between tasks in the shared baggage fleet. When the gap becomes
            // meaningful, show the parked aircraft instead of a stale pairing.
            else if (Time >= 550 && bTaxiChapterActive) {
                DesiredStage = 3; DesiredPreset = TEXT("Demo Taxi Follow");
            } else if (Time >= 800) {
                // Re-establish the full synthetic airport once the arrivals
                // have cleared the taxi chapter and before the baggage service
                // camera begins. The internship fixture has multiple active
                // aircraft here, making this a more informative wide cut than
                // holding on a single parked stand. This is camera selection
                // only; all aircraft and vehicle transforms still come from
                // the C++ simulator snapshot.
                DesiredStage = 5; DesiredPreset = TEXT("CEO Establishing");
            } else if (Time >= 550) { DesiredStage = 4; DesiredPreset = TEXT("Demo Stand Follow"); }
            else if (Time >= 400) { DesiredStage = 2; DesiredPreset = TEXT("Gate A1"); }
            else if (Time >= 160) { DesiredStage = 1; DesiredPreset = TEXT("Landside"); }
            else { DesiredStage = 0; DesiredPreset = TEXT("CEO Establishing"); }
        } else if (Subsystem->GetScenarioName().Equals(TEXT("turnaround_disrupted"), ESearchCase::IgnoreCase)) {
            if (Time >= 1200) { DesiredStage = 3; DesiredPreset = TEXT("Cinematic"); }
            else if (Time >= 125) { DesiredStage = 2; DesiredPreset = TEXT("Demo Service Follow"); }
            else if (Time >= 55) { DesiredStage = 1; DesiredPreset = TEXT("Gate A1"); }
            else { DesiredStage = 0; DesiredPreset = TEXT("Portfolio Overview"); }
        } else if (Subsystem->GetScenarioName().Equals(TEXT("ramplab_demo_airport"), ESearchCase::IgnoreCase)) {
            if (Time >= 800) { DesiredStage = 2; DesiredPreset = TEXT("Follow Aircraft"); }
            else if (Time >= 350) { DesiredStage = 1; DesiredPreset = TEXT("Gate A4"); }
            else { DesiredStage = 0; DesiredPreset = TEXT("Portfolio Overview"); }
        } else {
            DesiredStage = 6;
            DesiredPreset = TEXT("Service Roads");
        }
        if (DesiredStage != DemoCameraStage || AppliedCameraPreset != DesiredPreset) {
            // The first shot should be composed immediately. Blending from the
            // uninitialized camera transform exposes empty terrain at startup.
            const bool bFirstDemoShot = DemoCameraStage < 0;
            DemoCameraStage = DesiredStage;
            if (CameraComponent != nullptr && !bFirstDemoShot) {
                DemoCameraTransitionStartLocation = CameraComponent->GetComponentLocation();
                DemoCameraTransitionStartRotation = CameraComponent->GetComponentRotation();
                DemoCameraTransitionElapsed = 0.0f;
                bDemoCameraTransitionActive = true;
            }
            Subsystem->SetCameraPreset(DesiredPreset);
            ApplyCameraPreset(DesiredPreset);
            UE_LOG(LogRampLab, Display, TEXT("Internship demo camera stage=%d preset=%s simulation_seconds=%lld"),
                DesiredStage, *DesiredPreset, Time);
        }
    }
    MaybeCapture();
    TickVideoCapture();
    if (CaptureExitCountdown >= 0.0f) {
        CaptureExitCountdown -= DeltaSeconds;
        if (CaptureExitCountdown <= 0.0f) {
            CaptureExitCountdown = -1.0f;
            UE_LOG(LogRampLab, Display, TEXT("RampLab capture sequence complete; exiting after screenshot flush."));
            FPlatformMisc::RequestExit(false);
        }
    }
    if (Subsystem->IsFinished() && !bPerformanceReported) {
        int32 ActorCount = 0;
        for (TActorIterator<AActor> It(GetWorld()); It; ++It) ++ActorCount;
        const double ApproximateFps = RuntimeWallSeconds > 0.0 ? static_cast<double>(RuntimeFrames) / RuntimeWallSeconds : 0.0;
        UE_LOG(LogRampLab, Display, TEXT("RampLab runtime sanity: scenario=%s approximate_fps=%.1f actor_count=%d cesium_loading_is_asynchronous=true"),
            *Subsystem->GetScenarioName(), ApproximateFps, ActorCount);
        if (Subsystem->IsAutonomyMode()) {
            const auto* Autonomy = Subsystem->GetAutonomySnapshot();
            const double SimulationTime = Autonomy == nullptr ? 0.0 : Autonomy->timestamp_s;
            if (AutonomyLidarSensor != nullptr) {
                const double EffectiveRateHz = SimulationTime > 0.0
                    ? static_cast<double>(AutonomyLidarSensor->GetMeasuredCaptureCount()) / SimulationTime : 0.0;
                UE_LOG(LogRampLab, Display, TEXT("RampLab Unreal LiDAR metrics: frames=%llu effective_hz=%.2f rays=%d total_hits=%llu mean_capture_ms=%.4f"),
                    static_cast<unsigned long long>(AutonomyLidarSensor->GetMeasuredCaptureCount()), EffectiveRateHz,
                    AutonomyLidarSensor->RayCount,
                    static_cast<unsigned long long>(AutonomyLidarSensor->GetTotalHitReturns()),
                    AutonomyLidarSensor->GetMeanCaptureCostMilliseconds());
            }
            if (AutonomyCameraSensor != nullptr) {
                const double EffectiveRateHz = SimulationTime > 0.0
                    ? static_cast<double>(AutonomyCameraSensor->GetMeasuredCaptureCount()) / SimulationTime : 0.0;
                UE_LOG(LogRampLab, Display, TEXT("RampLab Unreal camera metrics: frames=%llu effective_hz=%.2f size=%dx%d mean_capture_ms=%.4f"),
                    static_cast<unsigned long long>(AutonomyCameraSensor->GetMeasuredCaptureCount()), EffectiveRateHz,
                    AutonomyCameraSensor->ImageWidth, AutonomyCameraSensor->ImageHeight,
                    AutonomyCameraSensor->GetMeanCaptureCostMilliseconds());
            }
        }
        bPerformanceReported = true;
    }
}

void ARampLabWorldActor::TickVideoCapture()
{
    if (!bVideoCaptureEnabled || bVideoCaptureFailed || bVideoCaptureComplete) return;
    if (!VideoFrameGrabber) {
        UGameEngine* GameEngine = Cast<UGameEngine>(GEngine);
        if (GameEngine == nullptr || !GameEngine->SceneViewport.IsValid()) return;
        const TSharedPtr<SViewport> ViewportWidget = GameEngine->SceneViewport->GetViewportWidget().Pin();
        if (!ViewportWidget.IsValid()
            || !FSlateApplication::Get().FindWidgetWindow(ViewportWidget.ToSharedRef()).IsValid()) return;
        const FIntPoint NativeViewportSize = GameEngine->SceneViewport->GetSize();
        if (NativeViewportSize.X <= 0 || NativeViewportSize.Y <= 0) return;
        VideoCaptureViewportWidth = NativeViewportSize.X;
        VideoCaptureViewportHeight = NativeViewportSize.Y;
        VideoCaptureChunkBuffer.Reserve(VideoCaptureViewportWidth * VideoCaptureViewportHeight * 4 * 30);
        VideoFrameGrabber = MakeUnique<FFrameGrabber>(
            GameEngine->SceneViewport.ToSharedRef(), NativeViewportSize, PF_B8G8R8A8, 4);
        VideoFrameGrabber->StartCapturingFrames();
        UE_LOG(LogRampLab, Display, TEXT("Packaged async viewport frame grabber attached to live game window at %dx%d"),
            VideoCaptureViewportWidth, VideoCaptureViewportHeight);
    }

    if (!bVideoCaptureScheduleInitialized) {
        VideoCaptureStartWallSeconds = RuntimeWallSeconds + VideoCaptureDelaySeconds;
        VideoCaptureNextFrameWallSeconds = VideoCaptureStartWallSeconds;
        bVideoCaptureScheduleInitialized = true;
    }
    while (VideoCaptureRequestedFrames < VideoCaptureTargetFrames
        && RuntimeWallSeconds + 1.0e-6 >= VideoCaptureNextFrameWallSeconds) {
        VideoFrameGrabber->CaptureThisFrame(nullptr);
        ++VideoCaptureRequestedFrames;
        VideoCaptureNextFrameWallSeconds = VideoCaptureStartWallSeconds
            + static_cast<double>(VideoCaptureRequestedFrames) / static_cast<double>(VideoCaptureFps);
    }

    if (VideoCaptureRequestedFrames >= VideoCaptureTargetFrames && !bVideoCaptureStopping) {
        VideoFrameGrabber->StopCapturingFrames();
        bVideoCaptureStopping = true;
    }

    TArray<FCapturedFrameData> CapturedFrames = VideoFrameGrabber->GetCapturedFrames();
    for (FCapturedFrameData& Frame : CapturedFrames) {
        if (Frame.BufferSize != FIntPoint(VideoCaptureViewportWidth, VideoCaptureViewportHeight)
            || Frame.ColorBuffer.Num() != VideoCaptureViewportWidth * VideoCaptureViewportHeight) {
            UE_LOG(LogRampLab, Error, TEXT("Packaged viewport returned invalid frame: %dx%d pixels=%d"),
                Frame.BufferSize.X, Frame.BufferSize.Y, Frame.ColorBuffer.Num());
            bVideoCaptureFailed = true;
            return;
        }
        VideoCaptureChunkBuffer.Append(reinterpret_cast<const uint8*>(Frame.ColorBuffer.GetData()),
            Frame.ColorBuffer.Num() * sizeof(FColor));
        ++VideoCaptureProcessedFrames;
        if (VideoCaptureProcessedFrames == 1 || VideoCaptureProcessedFrames % VideoCaptureFps == 0
            || VideoCaptureProcessedFrames == VideoCaptureTargetFrames) {
            UE_LOG(LogRampLab, Display, TEXT("Packaged async viewport video frame captured: %d/%d elapsed_seconds=%.3f"),
                VideoCaptureProcessedFrames, VideoCaptureTargetFrames,
                RuntimeWallSeconds - VideoCaptureStartWallSeconds);
        }
    }
    constexpr int32 ChunkFrames = 30;
    const int32 BytesPerFrame = VideoCaptureViewportWidth * VideoCaptureViewportHeight * 4;
    if (VideoCaptureChunkBuffer.Num() >= ChunkFrames * BytesPerFrame
        || (VideoCaptureProcessedFrames == VideoCaptureTargetFrames && !VideoCaptureChunkBuffer.IsEmpty())) {
        const FString ChunkPath = FPaths::Combine(VideoCaptureDirectory,
            FString::Printf(TEXT("chunk_%04d.bgra"), VideoCaptureChunkIndex++));
        TArray<uint8> Chunk = MoveTemp(VideoCaptureChunkBuffer);
        VideoCaptureChunkBuffer.Reserve(ChunkFrames * BytesPerFrame);
        auto WritesInFlight = VideoCaptureWritesInFlight;
        auto WriteErrors = VideoCaptureWriteErrors;
        WritesInFlight->Increment();
        Async(EAsyncExecution::ThreadPool, [ChunkPath, Chunk = MoveTemp(Chunk), WritesInFlight, WriteErrors]() mutable {
            if (!FFileHelper::SaveArrayToFile(Chunk, *ChunkPath)) WriteErrors->Increment();
            WritesInFlight->Decrement();
        });
    }
    if (bVideoCaptureStopping && CapturedFrames.IsEmpty() && !VideoFrameGrabber->HasOutstandingFrames()) {
        if (VideoCaptureProcessedFrames != VideoCaptureTargetFrames) {
            bVideoCaptureFailed = true;
            UE_LOG(LogRampLab, Error, TEXT("Packaged capture ended with %d/%d frames"), VideoCaptureProcessedFrames, VideoCaptureTargetFrames);
        } else if (VideoCaptureWritesInFlight->GetValue() == 0) {
            VideoFrameGrabber->Shutdown();
            VideoFrameGrabber.Reset();
            if (VideoCaptureWriteErrors->GetValue() == 0) CompleteVideoCapture();
            else { bVideoCaptureFailed = true; UE_LOG(LogRampLab, Error, TEXT("Packaged frame writer failed with %d chunk errors"), VideoCaptureWriteErrors->GetValue()); }
        }
    }
}

void ARampLabWorldActor::CompleteVideoCapture()
{
    if (bVideoCaptureComplete || bVideoCaptureFailed) return;
    bVideoCaptureComplete = true;
    const double ElapsedSeconds = FMath::Max(0.001, RuntimeWallSeconds - VideoCaptureStartWallSeconds);
    const double ObservedFps = static_cast<double>(VideoCaptureProcessedFrames) / ElapsedSeconds;
    const FString Manifest = FString::Printf(
        TEXT("{\n  \"status\": \"complete\",\n  \"frame_count\": %d,\n  \"target_fps\": %d,\n  \"viewport_width\": %d,\n  \"viewport_height\": %d,\n  \"elapsed_wall_seconds\": %.6f,\n  \"observed_capture_fps\": %.6f,\n  \"runtime_tick_fps\": %.6f\n}\n"),
        VideoCaptureProcessedFrames, VideoCaptureFps, VideoCaptureViewportWidth,
        VideoCaptureViewportHeight, ElapsedSeconds,
        ObservedFps, RuntimeWallSeconds > 0.0 ? static_cast<double>(RuntimeFrames) / RuntimeWallSeconds : 0.0);
    const FString ManifestPath = FPaths::Combine(VideoCaptureDirectory, TEXT("capture-complete.json"));
    if (!FFileHelper::SaveStringToFile(Manifest, *ManifestPath, FFileHelper::EEncodingOptions::ForceUTF8)) {
        bVideoCaptureComplete = false;
        bVideoCaptureFailed = true;
        UE_LOG(LogRampLab, Error, TEXT("Failed to write packaged video capture manifest: %s"), *ManifestPath);
        return;
    }
    UE_LOG(LogRampLab, Display,
        TEXT("Packaged viewport frame capture complete: frames=%d target_fps=%d observed_fps=%.2f runtime_tick_fps=%.2f manifest='%s'"),
        VideoCaptureProcessedFrames, VideoCaptureFps, ObservedFps,
        RuntimeWallSeconds > 0.0 ? static_cast<double>(RuntimeFrames) / RuntimeWallSeconds : 0.0, *ManifestPath);
}

void ARampLabWorldActor::ReconcileFleet(const std::vector<airside::autonomy::FleetVehicleSnapshot>& Snapshots)
{
    for(auto& Pair:AircraftActors)if(Pair.Value)Pair.Value->SetActorHiddenInGame(true);
    for(auto& Pair:AircraftWingActors)if(Pair.Value)Pair.Value->SetActorHiddenInGame(true);
    for(auto& Pair:VehicleActors)if(Pair.Value)Pair.Value->SetActorHiddenInGame(true);
    for(auto& Pair:VehicleDetailActors)if(Pair.Value)Pair.Value->SetActorHiddenInGame(true);
    for(auto& Pair:AircraftLabels)if(Pair.Value)Pair.Value->SetVisibility(false);
    for(auto& Pair:VehicleLabels)if(Pair.Value)Pair.Value->SetVisibility(false);
    uint32 Index=0;
    for(const auto& Vehicle:Snapshots){
        const FString Id=UTF8_TO_TCHAR(Vehicle.id.value.c_str());
        if(!FleetVehicleActors.Contains(Id)){
            auto* Actor=CreateMirrorActor(TEXT("FleetTug"),900100+Index,CubeMesh);Actor->GetStaticMeshComponent()->SetMaterial(0,AutonomyMaterial);Actor->SetActorScale3D(FVector(5.0f,2.4f,1.8f));FleetVehicleActors.Add(Id,Actor);
            auto* Label=CreateLabel(TEXT("FleetTugLabel"),900100+Index);FleetVehicleLabels.Add(Id,Label);
        }
        const auto& Pose=Vehicle.autonomy.ground_truth;const FVector Position=ToWorld(Pose.position,100.0f);auto Actor=FleetVehicleActors[Id];Actor->SetActorLocation(Position);Actor->SetActorRotation(FRotator(0.0f,FMath::RadiansToDegrees(Pose.heading_rad),0.0f));
        auto Label=FleetVehicleLabels[Id];Label->SetWorldLocation(Position+FVector(0.0f,0.0f,260.0f));Label->SetText(FText::FromString(FString::Printf(TEXT("%s -> %s | %s"),*Id,UTF8_TO_TCHAR(Vehicle.goal_node.c_str()),Vehicle.waiting?TEXT("WAITING"):Vehicle.autonomy.finished?TEXT("COMPLETE"):Pose.speed_mps<0.15?TEXT("STOPPED"):TEXT("MOVING"))));
        ++Index;
    }
    const FVector CameraLocation=CameraComponent->GetComponentLocation();for(const auto& Pair:FleetVehicleLabels)if(Pair.Value)Pair.Value->SetWorldRotation((CameraLocation-Pair.Value->GetComponentLocation()).Rotation());
}

void ARampLabWorldActor::CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult)
{
    CameraComponent->GetCameraView(DeltaTime, OutResult);
}

void ARampLabWorldActor::BuildTopology(const airside::SimulationSnapshot& Snapshot)
{
    const bool bDemoAirport = Snapshot.airport_design.has_value() && Snapshot.airport_design->name == "RampLab Demo Airport";
    const bool bShowRoutes = bDebugVisualization || FParse::Param(FCommandLine::Get(), TEXT("RampLabShowRoutes"));
    for (const auto& Road : Snapshot.roads) {
        if (bDemoAirport && !bShowRoutes) continue;
        if (RoadMeshes.Contains(Road.id.value())) continue;
        const auto* Source = FindNode(Snapshot, Road.source);
        const auto* Destination = FindNode(Snapshot, Road.destination);
        if (Source == nullptr || Destination == nullptr) continue;

        auto* Mesh = CreateMeshComponent(TEXT("Road"), Road.id.value(), CubeMesh);
        const FVector Start = ToWorld(Source->position_m, 8.0f);
        const FVector End = ToWorld(Destination->position_m, 8.0f);
        const FVector Delta = End - Start;
        Mesh->SetWorldLocation((Start + End) * 0.5f);
        Mesh->SetWorldRotation(FRotator(0.0f, FMath::RadiansToDegrees(FMath::Atan2(Delta.Y, Delta.X)), 0.0f));
        Mesh->SetWorldScale3D(FVector(Delta.Size2D() / 100.0f,
            bDemoAirport && Road.width_m > 0.0 ? Road.width_m : 4.5, 0.10f));
        UMaterialInstanceDynamic* PermissionMaterial = Road.crosses_runway ? RunwayCrossingRouteMaterial.Get()
            : Road.aircraft_allowed && !Road.ground_vehicle_allowed ? AircraftRouteMaterial.Get()
            : !Road.aircraft_allowed && Road.ground_vehicle_allowed ? GroundVehicleRouteMaterial.Get() : SharedRouteMaterial.Get();
        Mesh->SetMaterial(0, Road.enabled ? PermissionMaterial : RoadClosedMaterial.Get());
        RoadMeshes.Add(Road.id.value(), Mesh);

        auto* Barrier = CreateMeshComponent(TEXT("ClosureBarrier"), Road.id.value(), CubeMesh);
        Barrier->SetWorldLocation((Start + End) * 0.5f + FVector(0.0f, 0.0f, 70.0f));
        Barrier->SetWorldRotation(Mesh->GetComponentRotation());
        Barrier->SetWorldScale3D(FVector(0.6f, 5.6f, 0.8f));
        Barrier->SetMaterial(0, RoadClosedMaterial);
        Barrier->SetHiddenInGame(Road.enabled);
        ClosureBarriers.Add(Road.id.value(), Barrier);
    }

    if (bShowRoutes) for (const auto& Node : Snapshot.road_nodes) {
        auto* Marker = CreateMeshComponent(TEXT("RouteNode"), Node.id.value(), CylinderMesh);
        Marker->SetWorldLocation(ToWorld(Node.position_m, 42.0f));
        Marker->SetWorldScale3D(FVector(0.22f, 0.22f, 0.08f));
        Marker->SetMaterial(0, AircraftRouteMaterial);
        RouteNodeMeshes.Add(Node.id.value(), Marker);
        auto* Label = CreateLabel(TEXT("RouteNodeLabel"), Node.id.value());
        Label->SetText(FText::FromString(UTF8_TO_TCHAR(Node.name.c_str())));
        Label->SetWorldLocation(ToWorld(Node.position_m, 220.0f));
        RouteNodeLabels.Add(Node.id.value(), Label);
    }

    for (const auto& Gate : Snapshot.gates) {
        if (GateActors.Contains(Gate.id.value())) continue;
        auto* Actor = CreateMirrorActor(TEXT("Gate"), Gate.id.value(), CubeMesh);
        Actor->SetActorLocation(ToWorld(Gate.position_m, 0.0f));
        Actor->SetActorScale3D(FVector(8.0f, 8.0f, 0.35f));
        Actor->GetStaticMeshComponent()->SetMaterial(0, Gate.available ? GateOpenMaterial : GateOccupiedMaterial);
        // Gate availability is operational state, but the colored cube is a
        // diagnostic marker rather than airport surface paint. Keep the live
        // marker for explicit Debug mode and out of the presentation scene.
        Actor->SetActorHiddenInGame(!bDebugVisualization);
        GateActors.Add(Gate.id.value(), Actor);

        auto* Label = CreateLabel(TEXT("GateLabel"), Gate.id.value());
        Label->SetText(FText::FromString(UTF8_TO_TCHAR(Gate.name.c_str())));
        Label->SetWorldLocation(ToWorld(Gate.position_m, 500.0f));
        GateLabels.Add(Gate.id.value(), Label);
    }

    for (const auto& Aircraft : Snapshot.aircraft) {
        if (AircraftActors.Contains(Aircraft.id.value())) continue;
        // The synthetic snapshot has no authoritative aircraft type. Choose a
        // deterministic presentation mesh by stable entity ID only; this adds
        // no aircraft-type fact or operational decision. KAUO keeps its model.
        const uint32 PresentationVariant = bDemoAirport
            ? (Aircraft.id.value() - 1U) % 5U
            : (Aircraft.id.value() % 2U == 0U ? 0U : 1U);
        const bool bUseAmvlabVariant = PresentationVariant == 0U
            && AmvlabA320WithCc0GearMesh != nullptr;
        UStaticMesh* PresentationVariants[] = {
            AmvlabA320WithCc0GearMesh.Get(),
            RegionalAircraftMesh.Get(),
            Cc0TwinTurbopropCommuterMesh.Get(),
            Cc0RegionalJetAirlinerMesh.Get(),
            Cc0MidsizeBusinessJetMesh.Get(),
        };
        UStaticMesh* SelectedAircraftMesh = PresentationVariants[PresentationVariant];
        if (SelectedAircraftMesh == nullptr) {
            SelectedAircraftMesh = AmvlabA320WithCc0GearMesh != nullptr
                ? AmvlabA320WithCc0GearMesh.Get() : RegionalAircraftMesh.Get();
        }
        const bool bHasDedicatedModel = SelectedAircraftMesh != nullptr;
        const uint32 LiveryVariant = (Aircraft.id.value() - 1U) % 4U;
        TObjectPtr<UMaterialInstanceDynamic> AircraftAccentForEntity = AircraftAccentVariants.IsValidIndex(LiveryVariant)
            ? AircraftAccentVariants[LiveryVariant] : AircraftAccentMaterial;
        const TCHAR* AccentName = LiveryVariant == 1U ? TEXT("copper")
            : LiveryVariant == 2U ? TEXT("forest")
            : LiveryVariant == 3U ? TEXT("slate") : TEXT("azure");
        TObjectPtr<UMaterialInstanceDynamic> AircraftShellForEntity = AircraftShellVariants.IsValidIndex(LiveryVariant)
            ? AircraftShellVariants[LiveryVariant] : AircraftMaterial;
        auto* Actor = CreateMirrorActor(TEXT("Aircraft"), Aircraft.id.value(),
            bHasDedicatedModel ? SelectedAircraftMesh : SphereMesh.Get());
        Actor->SetActorScale3D(bHasDedicatedModel ? FVector::OneVector : FVector(31.0f, 3.35f, 3.35f));
        Actor->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        if (!bUseAmvlabVariant && bHasDedicatedModel
            && SelectedAircraftMesh->GetPathName().StartsWith(TEXT("/Game/RampLab/"))) {
            const auto& Slots = SelectedAircraftMesh->GetStaticMaterials();
            for (int32 MaterialIndex = 0; MaterialIndex < Slots.Num(); ++MaterialIndex) {
                const FString SlotName = Slots[MaterialIndex].MaterialSlotName.ToString();
                UMaterialInstanceDynamic* SlotMaterial = SlotName.Contains(TEXT("Glass")) ? AircraftGlassMaterial
                    : (SlotName.Contains(TEXT("Livery")) || SlotName.Contains(TEXT("Trim"))
                        || SlotName.Contains(TEXT("Accent"))) ? AircraftAccentForEntity
                    : SlotName.Contains(TEXT("Engine")) ? AircraftEngineMaterial
                    : (SlotName.Contains(TEXT("Tire")) || SlotName.Contains(TEXT("LandingGear")))
                        ? AircraftGearMaterial : AircraftMaterial;
                Actor->GetStaticMeshComponent()->SetMaterial(MaterialIndex, SlotMaterial);
            }
        } else if (bHasDedicatedModel && !bUseAmvlabVariant
            && SelectedAircraftMesh->GetPathName().StartsWith(TEXT("/Game/Goal53/"))) {
            const auto& Slots = SelectedAircraftMesh->GetStaticMaterials();
            for (int32 MaterialIndex = 0; MaterialIndex < Slots.Num(); ++MaterialIndex) {
                const FString SlotName = Slots[MaterialIndex].MaterialSlotName.ToString().ToLower();
                if (SlotName.Contains(TEXT("shell"))) {
                    Actor->GetStaticMeshComponent()->SetMaterial(MaterialIndex, AircraftShellForEntity);
                } else if (SlotName.Contains(TEXT("trim")) || SlotName.Contains(TEXT("accent"))
                    || SlotName.Contains(TEXT("livery"))) {
                    Actor->GetStaticMeshComponent()->SetMaterial(MaterialIndex, AircraftAccentForEntity);
                }
            }
            UE_LOG(LogRampLab, Display,
                TEXT("Synthetic aircraft livery: id=%u shell=%s accent=%s; stable-entity presentation only, simulator type and authority unchanged"),
                Aircraft.id.value(), AccentName, AccentName);
        } else if (!bHasDedicatedModel) {
            Actor->GetStaticMeshComponent()->SetMaterial(0, AircraftMaterial);
        }
        if (bUseAmvlabVariant) {
            const TCHAR* LiveryName = TEXT("azure");
            UMaterialInterface* LiveryMaterial = nullptr;
            if (LiveryVariant == 1U) {
                LiveryName = TEXT("amber");
                LiveryMaterial = AircraftLiveryAmberMaterial;
            } else if (LiveryVariant == 2U) {
                LiveryName = TEXT("forest");
                LiveryMaterial = AircraftLiveryForestMaterial;
            } else if (LiveryVariant == 0U) {
                LiveryName = AircraftLiveryPearlMaterial != nullptr ? TEXT("pearl") : TEXT("slate");
                LiveryMaterial = AircraftLiveryPearlMaterial != nullptr
                    ? AircraftLiveryPearlMaterial.Get() : AircraftLiverySlateMaterial.Get();
            }
            if (LiveryMaterial != nullptr)
                Actor->GetStaticMeshComponent()->SetMaterial(0, LiveryMaterial);
            UE_LOG(LogRampLab, Display,
                TEXT("Synthetic aircraft presentation: id=%u flight=%s mesh=AMVLabA320 livery=%s model_variant=%u; snapshot remains authoritative and no simulator type is inferred"),
                Aircraft.id.value(), UTF8_TO_TCHAR(Aircraft.flight_number.c_str()), LiveryName, PresentationVariant);
        } else if (bDemoAirport && bHasDedicatedModel) {
            UE_LOG(LogRampLab, Display,
                TEXT("Synthetic aircraft presentation: id=%u flight=%s mesh=%s model_variant=%u; snapshot remains authoritative and no simulator type is inferred"),
                Aircraft.id.value(), UTF8_TO_TCHAR(Aircraft.flight_number.c_str()),
                *SelectedAircraftMesh->GetName(), PresentationVariant);
        }
        if (bUseAmvlabVariant)
        {
            AddA320CabinGlazing(Actor, AircraftAccentMaterial, AircraftGlassMaterial);
            AddA320CockpitGlazing(Actor, AircraftCockpitFrameMaterial, AircraftGlassMaterial);
            if (LiveryVariant == 0U && AircraftLiveryPearlMaterial != nullptr)
                AddA320Waterline(Actor, AircraftGlassMaterial, AircraftAccentMaterial);
        }
        if (bUseAmvlabVariant && AircraftContactMaterial != nullptr) {
            // Wheel contact positions follow the fitted A320 gear in the source
            // asset. These soft, ground-only patches have no collision or
            // simulator role. One component batches all three patches.
            auto* Contact = NewObject<UProceduralMeshComponent>(this, *FString::Printf(
                TEXT("AircraftTireContact_%u_G%u"), Aircraft.id.value(), TopologyGeneration));
            Contact->SetupAttachment(SceneRoot);
            Contact->SetMobility(EComponentMobility::Movable);
            Contact->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Contact->SetCastShadow(false);
            TArray<FVector> Vertices, Normals;
            TArray<int32> Triangles;
            TArray<FVector2D> UVs;
            const auto AddContact = [&Vertices, &Normals, &Triangles, &UVs](
                float X, float Y, float HalfLength, float HalfWidth) {
                const int32 First = Vertices.Num();
                Vertices.Append({FVector(X-HalfLength,Y-HalfWidth,0), FVector(X+HalfLength,Y-HalfWidth,0),
                    FVector(X+HalfLength,Y+HalfWidth,0), FVector(X-HalfLength,Y+HalfWidth,0)});
                Normals.Append({FVector::UpVector,FVector::UpVector,FVector::UpVector,FVector::UpVector});
                UVs.Append({FVector2D(0,0),FVector2D(1,0),FVector2D(1,1),FVector2D(0,1)});
                Triangles.Append({First,First+2,First+1,First,First+3,First+2});
            };
            AddContact(65.3f, -379.5f, 95.0f, 85.0f);
            AddContact(65.3f, 379.5f, 95.0f, 85.0f);
            AddContact(1329.3f, 0.0f, 70.0f, 65.0f);
            Contact->CreateMeshSection(0, Vertices, Triangles, Normals, UVs, {}, {}, false);
            Contact->SetMaterial(0, AircraftContactMaterial);
            Contact->RegisterComponent();
            AircraftContactShadows.Add(Aircraft.id.value(), Contact);
        }
        AircraftActors.Add(Aircraft.id.value(), Actor);

        auto* Label = CreateLabel(TEXT("AircraftLabel"), Aircraft.id.value());
        Label->SetText(FText::FromString(UTF8_TO_TCHAR(Aircraft.flight_number.c_str())));
        AircraftLabels.Add(Aircraft.id.value(), Label);
        if (bHasDedicatedModel) continue;

        auto* Wings = CreateMirrorActor(TEXT("AircraftWings"), Aircraft.id.value(), SphereMesh);
        Wings->SetActorScale3D(FVector(6.0f, 35.0f, 0.20f));
        Wings->GetStaticMeshComponent()->SetMaterial(0, AircraftMaterial);
        AircraftWingActors.Add(Aircraft.id.value(), Wings);

        TArray<TObjectPtr<AStaticMeshActor>> Details;
        auto AddAircraftPart = [this, &Details, &Aircraft](const FString& Part, UStaticMesh* Mesh, FVector Scale) {
            auto* DetailPart = CreateMirrorActor(Part, Aircraft.id.value(), Mesh);
            DetailPart->SetActorScale3D(Scale);
            DetailPart->GetStaticMeshComponent()->SetMaterial(0, AircraftMaterial);
            Details.Add(DetailPart);
            return DetailPart;
        };
        AddAircraftPart(TEXT("AircraftTailplane"), CubeMesh, FVector(4.5f, 11.5f, 0.18f));
        AddAircraftPart(TEXT("AircraftFin"), ConeMesh, FVector(1.5f, 0.38f, 2.2f));
        AddAircraftPart(TEXT("AircraftEngineL"), CylinderMesh, FVector(1.60f, 1.60f, 4.2f));
        AddAircraftPart(TEXT("AircraftEngineR"), CylinderMesh, FVector(1.60f, 1.60f, 4.2f));
        AddAircraftPart(TEXT("AircraftNose"), ConeMesh, FVector(1.15f, 1.15f, 3.8f));
        AddAircraftPart(TEXT("AircraftTailCone"), ConeMesh, FVector(1.05f, 1.05f, 2.4f));
        for (int32 Gear = 0; Gear < 3; ++Gear) {
            auto* Wheel = AddAircraftPart(TEXT("AircraftLandingWheel"), CylinderMesh, FVector(0.44f, 0.44f, 0.30f));
            Wheel->GetStaticMeshComponent()->SetMaterial(0, AircraftGearMaterial);
        }
        for (int32 Strut = 0; Strut < 3; ++Strut) {
            auto* GearStrut = AddAircraftPart(TEXT("AircraftLandingStrut"), CubeMesh, FVector(0.14f, 0.14f, Strut == 2 ? 3.0f : 3.4f));
            GearStrut->GetStaticMeshComponent()->SetMaterial(0, AircraftGearMaterial);
        }
        for (int32 Side = 0; Side < 2; ++Side) {
            auto* CockpitGlass = AddAircraftPart(TEXT("AircraftCockpitGlass"), CubeMesh, FVector(1.8f, 0.2f, 0.65f));
            CockpitGlass->GetStaticMeshComponent()->SetMaterial(0, AircraftGlassMaterial);
            auto* Livery = AddAircraftPart(TEXT("AircraftLiveryStripe"), CubeMesh, FVector(12.0f, 0.07f, 0.12f));
            Livery->GetStaticMeshComponent()->SetMaterial(0, AircraftAccentMaterial);
        }
        if (Details.IsValidIndex(1)) Details[1]->GetStaticMeshComponent()->SetMaterial(0, AircraftAccentMaterial);
        for (int32 Engine = 2; Engine <= 3 && Details.IsValidIndex(Engine); ++Engine)
            Details[Engine]->GetStaticMeshComponent()->SetMaterial(0, AircraftEngineMaterial);
        AircraftDetailActors.Add(Aircraft.id.value(), MoveTemp(Details));

        auto* CabinWindows = NewObject<UInstancedStaticMeshComponent>(this,
            *FString::Printf(TEXT("AircraftCabinWindows_%u_G%u"), Aircraft.id.value(), TopologyGeneration));
        CabinWindows->SetupAttachment(SceneRoot);
        CabinWindows->SetStaticMesh(CubeMesh);
        CabinWindows->SetMobility(EComponentMobility::Movable);
        CabinWindows->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        CabinWindows->SetMaterial(0, AircraftGlassMaterial);
        CabinWindows->RegisterComponent();
        for (int32 Side = 0; Side < 2; ++Side) {
            const float SideSign = Side == 0 ? -1.0f : 1.0f;
            for (int32 Window = 0; Window < 10; ++Window) {
                const float Longitudinal = 1100.0f - Window * 210.0f;
                const FVector LocalOffset(Longitudinal, SideSign * 152.0f, 68.0f);
                CabinWindows->AddInstance(FTransform(FRotator::ZeroRotator, LocalOffset,
                    FVector(0.32f, 0.08f, 0.28f)));
            }
        }
        AircraftCabinWindows.Add(Aircraft.id.value(), CabinWindows);

    }

    for (const auto& Vehicle : Snapshot.vehicles) {
        if (VehicleActors.Contains(Vehicle.id.value())) continue;
        const bool bFuel = Vehicle.type == airside::ServiceType::Fueling;
        const bool bBaggage = Vehicle.type == airside::ServiceType::Baggage
            || Vehicle.type == airside::ServiceType::BaggageLoad;
        const bool bPushback = Vehicle.type == airside::ServiceType::Pushback;
        // Use the project-owned original tractor and varied trailer models for
        // the live demo. Keep the CC0 Tevy family as a fallback if those
        // imported project meshes are unavailable in a packaged build.
        const bool bTevyBaggage = bDemoAirport && bBaggage
            && BaggageServiceVehicleMesh == nullptr
            && TevyBaggageTractorMesh != nullptr;
        UStaticMesh* DedicatedMesh = bFuel ? FuelServiceVehicleMesh.Get()
            : (bPushback ? PushbackServiceVehicleMesh.Get()
                : (bTevyBaggage ? TevyBaggageTractorMesh.Get() : BaggageServiceVehicleMesh.Get()));
        const bool bHasDedicatedMesh = DedicatedMesh != nullptr;
        auto* Actor = CreateMirrorActor(TEXT("Vehicle"), Vehicle.id.value(), bHasDedicatedMesh ? DedicatedMesh : CubeMesh.Get());
        if ((bBaggage || bPushback) && bHasDedicatedMesh) {
            UE_LOG(LogRampLab, Display,
                TEXT("Simulator-driven %s vehicle id=%u uses project-owned GSE mesh=%s; transforms remain snapshot-driven"),
                bPushback ? TEXT("pushback") : TEXT("baggage"), Vehicle.id.value(), *DedicatedMesh->GetPathName());
        }
        Actor->SetActorScale3D(bHasDedicatedMesh ? FVector::OneVector
            : (bFuel ? FVector(9.0f, 3.1f, 1.0f) : FVector(3.5f, 2.0f, 1.2f)));
        if (bHasDedicatedMesh && DedicatedMesh->GetPathName().StartsWith(TEXT("/Game/Goal53/"))
            && !DedicatedMesh->GetPathName().Contains(TEXT("SM_TevyBaggageTractor")))
            Actor->GetStaticMeshComponent()->SetRelativeRotation(FRotator(0.0f, -90.0f, 0.0f));
        Actor->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        if (bHasDedicatedMesh) {
            if (bFuel && DedicatedMesh->GetPathName().StartsWith(TEXT("/Game/Goal53/GSE/"))) {
                // The high-metallic alloy can read as black without a local
                // reflection capture. Retain its PBR texture and tint while
                // making the wheel dishes legible in daylight.
                const auto& Slots = DedicatedMesh->GetStaticMaterials();
                for (int32 Index = 0; Index < Slots.Num(); ++Index) {
                    if (!Slots[Index].MaterialSlotName.ToString().Contains(TEXT("wheel_alloy"), ESearchCase::IgnoreCase)) continue;
                    if (auto* Alloy = UMaterialInstanceDynamic::Create(
                            Actor->GetStaticMeshComponent()->GetMaterial(Index), this)) {
                        Alloy->SetScalarParameterValue(TEXT("GSEMetallic"), 0.22f);
                        Alloy->SetScalarParameterValue(TEXT("GSEBaseRoughness"), 0.46f);
                        Actor->GetStaticMeshComponent()->SetMaterial(Index, Alloy);
                    }
                }
            }
            if (DedicatedMesh->GetPathName().StartsWith(TEXT("/Game/RampLab/"))) {
                const auto& Slots = DedicatedMesh->GetStaticMaterials();
                for (int32 MaterialIndex = 0; MaterialIndex < Slots.Num(); ++MaterialIndex) {
                    const FString SlotName = Slots[MaterialIndex].MaterialSlotName.ToString();
                    UMaterialInterface* SlotMaterial = bFuel ? FuelMaterial.Get() : BaggageMaterial.Get();
                    if (SlotName.Contains(TEXT("Glass"))) SlotMaterial = AircraftGlassMaterial.Get();
                    else if (SlotName.Contains(TEXT("Rubber"))) SlotMaterial = AircraftGearMaterial.Get();
                    else if (SlotName.Contains(TEXT("Metal")) || SlotName.Contains(TEXT("Aluminum"))) SlotMaterial = AircraftEngineMaterial.Get();
                    else if (SlotName.Contains(TEXT("Tank"))) SlotMaterial = AircraftEngineMaterial.Get();
                    else if (SlotName.Contains(TEXT("Safety")) || SlotName.Contains(TEXT("Luggage"))) SlotMaterial = FuelMaterial.Get();
                    Actor->GetStaticMeshComponent()->SetMaterial(MaterialIndex, SlotMaterial);
                }
            }
        } else {
            Actor->GetStaticMeshComponent()->SetMaterial(0, bFuel ? FuelMaterial : BaggageMaterial);
            auto* Detail = CreateMirrorActor(TEXT("VehicleDetail"), Vehicle.id.value(), bFuel ? CylinderMesh.Get() : CubeMesh.Get());
            Detail->SetActorScale3D(bFuel ? FVector(1.45f, 1.45f, 5.2f) : FVector(3.2f, 2.0f, 1.2f));
            if (bFuel) Detail->SetActorRotation(FRotator(90.0f, 0.0f, 0.0f));
            Detail->GetStaticMeshComponent()->SetMaterial(0, bFuel ? AircraftMaterial : BaggageMaterial);
            VehicleDetailActors.Add(Vehicle.id.value(), Detail);

            TArray<TObjectPtr<AStaticMeshActor>> Accessories;
            auto AddVehiclePart = [this, &Accessories, &Vehicle](const FString& Part, UStaticMesh* Mesh, FVector Scale, const FLinearColor& Color) {
                auto* Accessory = CreateMirrorActor(Part, Vehicle.id.value(), Mesh);
                Accessory->SetActorScale3D(Scale);
                Accessory->GetStaticMeshComponent()->SetMaterial(0, CreateMaterial(Color));
                Accessories.Add(Accessory);
                return Accessory;
            };
            AddVehiclePart(TEXT("VehicleCab"), CubeMesh.Get(), FVector(2.4f, 2.2f, 1.8f), FLinearColor(0.72f, 0.75f, 0.72f));
            AddVehiclePart(TEXT("VehicleGlass"), CubeMesh.Get(), FVector(1.35f, 2.05f, 0.72f), FLinearColor(0.11f, 0.24f, 0.28f));
            for (int32 Wheel = 0; Wheel < 4; ++Wheel)
                AddVehiclePart(TEXT("VehicleWheel"), CylinderMesh.Get(), FVector(0.42f, 0.42f, 0.34f), FLinearColor(0.018f, 0.020f, 0.022f));
            if (!bFuel) {
                AddVehiclePart(TEXT("BaggageCartWheelL"), CylinderMesh.Get(), FVector(0.38f, 0.38f, 0.30f), FLinearColor(0.018f, 0.020f, 0.022f));
                AddVehiclePart(TEXT("BaggageCartWheelR"), CylinderMesh.Get(), FVector(0.38f, 0.38f, 0.30f), FLinearColor(0.018f, 0.020f, 0.022f));
            } else {
                AddVehiclePart(TEXT("FuelTankSafetyBandL"), CubeMesh.Get(), FVector(3.3f, 0.08f, 0.18f), FLinearColor(0.98f, 0.58f, 0.045f));
                AddVehiclePart(TEXT("FuelTankSafetyBandR"), CubeMesh.Get(), FVector(3.3f, 0.08f, 0.18f), FLinearColor(0.98f, 0.58f, 0.045f));
            }
            VehicleAccessoryActors.Add(Vehicle.id.value(), MoveTemp(Accessories));
        }
        UStaticMesh* CartVariants[] = {
            bTevyBaggage ? TevyBaggageCart1Mesh.Get() : BaggageCartVariant1Mesh.Get(),
            bTevyBaggage ? TevyBaggageCart2Mesh.Get() : BaggageCartVariant2Mesh.Get(),
            bTevyBaggage ? TevyBaggageCart3Mesh.Get() : BaggageCartVariant3Mesh.Get()};
        const bool bHasBaggageCartMesh = BaggageCartMesh != nullptr
            || CartVariants[0] != nullptr || CartVariants[1] != nullptr || CartVariants[2] != nullptr;
        if (bBaggage && bHasBaggageCartMesh) {
            TArray<AStaticMeshActor*> Carts;
            for (int32 CartIndex = 0; CartIndex < 3; ++CartIndex) {
                UStaticMesh* CartMesh = CartVariants[CartIndex] != nullptr
                    ? CartVariants[CartIndex] : BaggageCartMesh.Get();
                if (CartMesh == nullptr) continue;
                auto* Cart = CreateMirrorActor(TEXT("BaggageCart"), Vehicle.id.value(), CartMesh);
                Cart->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                if (!bTevyBaggage)
                    Cart->GetStaticMeshComponent()->SetRelativeRotation(FRotator(0.0f, -90.0f, 0.0f));
                Carts.Add(Cart);
            }
            VehicleCartActors.Add(Vehicle.id.value(), MoveTemp(Carts));
        }
        if (bTevyBaggage && TevyTractorWheelLeftMesh != nullptr
            && TevyTractorWheelRightMesh != nullptr && TevyCartWheelLeftMesh != nullptr
            && TevyCartWheelRightMesh != nullptr) {
            TArray<UInstancedStaticMeshComponent*> Wheels;
            UStaticMesh* WheelMeshes[] = {TevyTractorWheelLeftMesh.Get(),
                TevyTractorWheelRightMesh.Get(), TevyCartWheelLeftMesh.Get(), TevyCartWheelRightMesh.Get()};
            const TCHAR* WheelNames[] = {TEXT("TractorLeft"), TEXT("TractorRight"), TEXT("CartLeft"), TEXT("CartRight")};
            for (int32 Group = 0; Group < UE_ARRAY_COUNT(WheelMeshes); ++Group) {
                auto* Component = NewObject<UInstancedStaticMeshComponent>(this,
                    *FString::Printf(TEXT("Tevy%sWheels_%u_G%u"), WheelNames[Group], Vehicle.id.value(), TopologyGeneration));
                Component->SetupAttachment(SceneRoot);
                Component->SetMobility(EComponentMobility::Movable);
                Component->SetStaticMesh(WheelMeshes[Group]);
                Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                // The parent vehicle/cart body supplies the contact shadow;
                // wheel-only shadows add many small casters to the mobile scene.
                Component->SetCastShadow(false);
                Component->SetHiddenInGame(true);
                Component->RegisterComponent();
                Wheels.Add(Component);
            }
            for (int32 WheelIndex = 0; WheelIndex < 2; ++WheelIndex) {
                Wheels[0]->AddInstance(FTransform(FRotator::ZeroRotator, FVector(0.0f, 0.0f, -100000.0f)));
                Wheels[1]->AddInstance(FTransform(FRotator::ZeroRotator, FVector(0.0f, 0.0f, -100000.0f)));
            }
            if (const TArray<AStaticMeshActor*>* Carts = VehicleCartActors.Find(Vehicle.id.value())) {
                for (int32 CartIndex = 0; CartIndex < Carts->Num(); ++CartIndex) {
                    for (int32 WheelIndex = 0; WheelIndex < 2; ++WheelIndex) {
                        Wheels[2]->AddInstance(FTransform(FRotator::ZeroRotator, FVector(0.0f, 0.0f, -100000.0f)));
                        Wheels[3]->AddInstance(FTransform(FRotator::ZeroRotator, FVector(0.0f, 0.0f, -100000.0f)));
                    }
                }
            }
            VehicleWheelComponents.Add(Vehicle.id.value(), MoveTemp(Wheels));
        }
        VehicleActors.Add(Vehicle.id.value(), Actor);

        auto* Label = CreateLabel(TEXT("VehicleLabel"), Vehicle.id.value());
        VehicleLabels.Add(Vehicle.id.value(), Label);
    }
    bTopologyBuilt = true;
    UE_LOG(LogTemp, Display, TEXT("RampLab topology built: %d roads, %d gates, %d aircraft, %d vehicles"),
        RoadMeshes.Num(), GateActors.Num(), AircraftActors.Num(), VehicleActors.Num());
}

void ARampLabWorldActor::ClearTopology()
{
    // Actor/component destruction is deferred until the end of the frame. Give
    // the replacement topology a fresh namespace so a same-frame scenario
    // switch never collides with objects that are pending destruction.
    ++TopologyGeneration;
    for (auto& Pair : RoadMeshes) if (Pair.Value) Pair.Value->DestroyComponent();
    for (auto& Pair : RouteNodeMeshes) if (Pair.Value) Pair.Value->DestroyComponent();
    for (auto& Pair : RouteNodeLabels) if (Pair.Value) Pair.Value->DestroyComponent();
    for (auto& Pair : ClosureBarriers) if (Pair.Value) Pair.Value->DestroyComponent();
    for (auto& Pair : GateLabels) if (Pair.Value) Pair.Value->DestroyComponent();
    for (auto& Pair : AircraftLabels) if (Pair.Value) Pair.Value->DestroyComponent();
    for (auto& Pair : VehicleLabels) if (Pair.Value) Pair.Value->DestroyComponent();
    for (auto& Pair : GateActors) if (Pair.Value) Pair.Value->Destroy();
    for (auto& Pair : AircraftActors) if (Pair.Value) Pair.Value->Destroy();
    for (auto& Pair : AircraftWingActors) if (Pair.Value) Pair.Value->Destroy();
    for (auto& Pair : AircraftCabinWindows) if (Pair.Value) Pair.Value->DestroyComponent();
    for (auto& Pair : AircraftContactShadows) if (Pair.Value) Pair.Value->DestroyComponent();
    for (auto& Pair : AircraftDetailActors) for (auto& Part : Pair.Value) if (Part) Part->Destroy();
    for (auto& Pair : VehicleActors) if (Pair.Value) Pair.Value->Destroy();
    for (auto& Pair : VehicleDetailActors) if (Pair.Value) Pair.Value->Destroy();
    for (auto& Pair : VehicleAccessoryActors) for (auto& Part : Pair.Value) if (Part) Part->Destroy();
    for (auto& Pair : VehicleCartActors) for (auto& Cart : Pair.Value) if (Cart) Cart->Destroy();
    for (auto& Pair : VehicleWheelComponents) for (auto& Wheel : Pair.Value) if (Wheel) Wheel->DestroyComponent();
    for (auto& Pair : VehicleServiceHoseActors) for (auto& Part : Pair.Value) if (Part) Part->Destroy();
    for (auto& Pair : FleetVehicleLabels) if (Pair.Value) Pair.Value->DestroyComponent();
    for (auto& Pair : FleetVehicleActors) if (Pair.Value) Pair.Value->Destroy();
    RoadMeshes.Empty();
    RouteNodeMeshes.Empty();
    RouteNodeLabels.Empty();
    ClosureBarriers.Empty();
    GateLabels.Empty();
    AircraftLabels.Empty();
    VehicleLabels.Empty();
    GateActors.Empty();
    AircraftActors.Empty();
    AircraftWingActors.Empty();
    AircraftCabinWindows.Empty();
    AircraftContactShadows.Empty();
    AircraftDetailActors.Empty();
    AircraftPresentationPoses.Empty();
    VehicleActors.Empty();
    VehicleDetailActors.Empty();
    VehicleAccessoryActors.Empty();
    VehicleCartActors.Empty();
    VehicleWheelComponents.Empty();
    BaggageVehicleTrails.Empty();
    BaggageVehicleArticulationLogSeconds.Empty();
    BaggageVehiclePreviousRenderedPositions.Empty();
    BaggageVehicleWheelRollDegrees.Empty();
    BaggageCartPreviousRenderedPositions.Empty();
    BaggageCartWheelRollDegrees.Empty();
    VehicleServiceHoseActors.Empty();
    FleetVehicleLabels.Empty(); FleetVehicleActors.Empty();
    if (AutonomyVehicleActor) AutonomyVehicleActor->Destroy();
    if (GnssMarkerActor) GnssMarkerActor->Destroy();
    for (auto& Actor : AutonomyObstacleActors) if (Actor) Actor->Destroy();
    AutonomyVehicleActor = nullptr;
    GnssMarkerActor = nullptr;
    AutonomyLidarSensor = nullptr;
    AutonomyCameraSensor = nullptr;
    AutonomyObstacleActors.Empty();
    AutonomyTrail.Reset();
    bAutonomyTopologyBuilt = false;
    LastAutonomyTrailSampleTime = -1.0;
}

void ARampLabWorldActor::BuildAutonomyTopology(const airside::autonomy::AutonomySnapshot& Snapshot)
{
    for (auto& Pair : AircraftActors) if (Pair.Value) Pair.Value->SetActorHiddenInGame(true);
    for (auto& Pair : AircraftWingActors) if (Pair.Value) Pair.Value->SetActorHiddenInGame(true);
    for (auto& Pair : AircraftCabinWindows) if (Pair.Value) Pair.Value->SetHiddenInGame(true);
    for (auto& Pair : AircraftContactShadows) if (Pair.Value) Pair.Value->SetHiddenInGame(true);
    for (auto& Pair : VehicleActors) if (Pair.Value) Pair.Value->SetActorHiddenInGame(true);
    for (auto& Pair : VehicleDetailActors) if (Pair.Value) Pair.Value->SetActorHiddenInGame(true);
    for (auto& Pair : VehicleWheelComponents) for (auto& Wheel : Pair.Value)
        if (Wheel) Wheel->SetHiddenInGame(true);
    for (auto& Pair : AircraftLabels) if (Pair.Value) Pair.Value->SetVisibility(false);
    for (auto& Pair : VehicleLabels) if (Pair.Value) Pair.Value->SetVisibility(false);
    AutonomyVehicleActor = CreateMirrorActor(TEXT("AutonomyTug"), 900001, CubeMesh);
    AutonomyVehicleActor->SetActorScale3D(FVector(6.5f, 3.4f, 1.7f));
    AutonomyVehicleActor->GetStaticMeshComponent()->SetMaterial(0, AutonomyMaterial);
    GnssMarkerActor = CreateMirrorActor(TEXT("GnssEstimate"), 900002, CylinderMesh);
    GnssMarkerActor->SetActorScale3D(FVector(0.35f, 0.35f, 0.35f));
    GnssMarkerActor->GetStaticMeshComponent()->SetMaterial(0, GnssMaterial);
    uint32 Id = 910000;
    for (const auto& Obstacle : Snapshot.obstacles) {
        auto* Actor = CreateMirrorActor(TEXT("AutonomyObstacle"), Id++, CubeMesh);
        Actor->SetActorLocation(ToWorld(Obstacle.center, 55.0f));
        Actor->SetActorScale3D(FVector(static_cast<float>(Obstacle.radius_m*2.0), static_cast<float>(Obstacle.radius_m*2.0), 1.1f));
        Actor->GetStaticMeshComponent()->SetMaterial(0, ObstacleMaterial);
        Actor->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Actor->GetStaticMeshComponent()->SetCollisionResponseToAllChannels(ECR_Ignore);
        Actor->GetStaticMeshComponent()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
        AutonomyObstacleActors.Add(Actor);
    }
    AutonomyLidarSensor = NewObject<URampLabLidarSensorComponent>(AutonomyVehicleActor, TEXT("RampLabLidar"));
    AutonomyLidarSensor->SetupAttachment(AutonomyVehicleActor->GetRootComponent());
    const auto* Subsystem = GetGameInstance()->GetSubsystem<URampLabSimulationSubsystem>();
    const auto* SensorScenario = Subsystem == nullptr ? nullptr : Subsystem->GetAutonomyScenario();
    const auto LidarExtrinsics = SensorScenario == nullptr
        ? airside::autonomy::SensorExtrinsics{3.40, 0.0, -0.30, 0.0}
        : SensorScenario->sensors.lidar_extrinsics;
    AutonomyLidarSensor->SetRelativeLocation(FVector(LidarExtrinsics.x_m * 100.0, LidarExtrinsics.y_m * 100.0, LidarExtrinsics.z_m * 100.0));
    AutonomyLidarSensor->SetRelativeRotation(FRotator(0.0, FMath::RadiansToDegrees(LidarExtrinsics.yaw_rad), 0.0));
    if (SensorScenario != nullptr) {
        AutonomyLidarSensor->UpdateRateHz = static_cast<float>(SensorScenario->sensors.lidar_hz);
        AutonomyLidarSensor->RayCount = static_cast<int32>(SensorScenario->sensors.lidar_beams);
        AutonomyLidarSensor->HorizontalFovDegrees = FMath::RadiansToDegrees(static_cast<float>(SensorScenario->sensors.lidar_fov_rad));
        AutonomyLidarSensor->MinimumRangeMeters = static_cast<float>(SensorScenario->sensors.lidar_min_range_m);
        AutonomyLidarSensor->MaximumRangeMeters = static_cast<float>(SensorScenario->sensors.lidar_max_range_m);
    }
    AutonomyLidarSensor->RegisterComponent();
    AutonomyCameraSensor = NewObject<URampLabCameraSensorComponent>(AutonomyVehicleActor, TEXT("RampLabCamera"));
    AutonomyCameraSensor->SetupAttachment(AutonomyVehicleActor->GetRootComponent());
    const auto CameraExtrinsics = SensorScenario == nullptr
        ? airside::autonomy::SensorExtrinsics{3.40, 0.0, 0.0, 0.0}
        : SensorScenario->sensors.camera_extrinsics;
    AutonomyCameraSensor->SetRelativeLocation(FVector(CameraExtrinsics.x_m * 100.0, CameraExtrinsics.y_m * 100.0, CameraExtrinsics.z_m * 100.0));
    AutonomyCameraSensor->SetRelativeRotation(FRotator(0.0, FMath::RadiansToDegrees(CameraExtrinsics.yaw_rad), 0.0));
    if (SensorScenario != nullptr) AutonomyCameraSensor->UpdateRateHz = static_cast<float>(SensorScenario->sensors.camera_hz);
    AutonomyCameraSensor->RegisterComponent();
    bAutonomyTopologyBuilt = true;
}

void ARampLabWorldActor::ReconcileAutonomy(const airside::autonomy::AutonomySnapshot& Snapshot)
{
    if (!AutonomyVehicleActor || !GnssMarkerActor) return;
    const auto p = Snapshot.ground_truth.position;
    const FVector Position = ToWorld(p, 100.0f);
    AutonomyVehicleActor->SetActorLocation(Position);
    const FVector Ahead = ToWorld({p.x_m + std::cos(Snapshot.ground_truth.heading_rad), p.y_m + std::sin(Snapshot.ground_truth.heading_rad)}, 100.0f);
    const FVector Direction = Ahead - Position;
    AutonomyVehicleActor->SetActorRotation(FRotator(0.0f, FMath::RadiansToDegrees(FMath::Atan2(Direction.Y, Direction.X)), 0.0f));
    if (AutonomyLidarSensor != nullptr && AutonomyLidarSensor->CaptureAtSimulationTime(Snapshot.timestamp_s)) {
        std::size_t HitCount = 0;
        for (const float Range : AutonomyLidarSensor->RangesMeters) {
            if (Range < AutonomyLidarSensor->MaximumRangeMeters) ++HitCount;
        }
        if (AutonomyLidarSensor->Metadata.Sequence == 1 || HitCount > 0) {
            UE_LOG(LogRampLab, Display, TEXT("Unreal LiDAR frame=%s seq=%llu sim_time=%.2f rays=%d hits=%llu"),
                *AutonomyLidarSensor->Metadata.FrameId,
                static_cast<unsigned long long>(AutonomyLidarSensor->Metadata.Sequence),
                Snapshot.timestamp_s, AutonomyLidarSensor->RangesMeters.Num(),
                static_cast<unsigned long long>(HitCount));
        }
    }
    if (AutonomyCameraSensor != nullptr && AutonomyCameraSensor->CaptureAtSimulationTime(Snapshot.timestamp_s) &&
        AutonomyCameraSensor->Metadata.Sequence == 1) {
        UE_LOG(LogRampLab, Display, TEXT("Unreal RGB camera frame=%s seq=%llu sim_time=%.2f size=%dx%d horizontal_fov=%.1f"),
            *AutonomyCameraSensor->Metadata.FrameId,
            static_cast<unsigned long long>(AutonomyCameraSensor->Metadata.Sequence),
            Snapshot.timestamp_s, AutonomyCameraSensor->ImageWidth, AutonomyCameraSensor->ImageHeight,
            AutonomyCameraSensor->HorizontalFovDegrees);
    }
    if (Snapshot.sensors.gnss) GnssMarkerActor->SetActorLocation(ToWorld(Snapshot.sensors.gnss->position, 150.0f));
    for (std::size_t i=1; i<Snapshot.mission.waypoints.size(); ++i) {
        DrawDebugLine(GetWorld(), ToWorld(Snapshot.mission.waypoints[i-1], 90.0f), ToWorld(Snapshot.mission.waypoints[i], 90.0f), FColor(20, 125, 245), false, 0.0f, 0, 22.0f);
    }
    if (Snapshot.timestamp_s-LastAutonomyTrailSampleTime>=0.2) {
        AutonomyTrail.Add(Position);
        LastAutonomyTrailSampleTime=Snapshot.timestamp_s;
        if (AutonomyTrail.Num()>1200) AutonomyTrail.RemoveAt(0,200,EAllowShrinking::No);
    }
    for (int32 i=1;i<AutonomyTrail.Num();++i) DrawDebugLine(GetWorld(),AutonomyTrail[i-1],AutonomyTrail[i],FColor(255,145,20),false,0.0f,0,8.0f);
    // Keep sensor rays available in explicit diagnostic mode, but out of normal
    // presentation captures. They are useful perception evidence and otherwise
    // read as a bright debug line across the synthetic apron.
    const bool bShowSensorRays = bDebugVisualization
        || FParse::Param(FCommandLine::Get(), TEXT("RampLabShowSensorRays"));
    if (bShowSensorRays && AutonomyLidarSensor != nullptr && AutonomyLidarSensor->Metadata.bValid) {
        const auto& Ranges=AutonomyLidarSensor->RangesMeters;
        const std::size_t stride=std::max<std::size_t>(1,static_cast<std::size_t>(Ranges.Num())/60);
        const double AngleMin=FMath::DegreesToRadians(-AutonomyLidarSensor->HorizontalFovDegrees*0.5);
        const double AngleIncrement=-2.0*AngleMin/static_cast<double>(std::max(1,Ranges.Num()-1));
        for(std::size_t i=0;i<static_cast<std::size_t>(Ranges.Num());i+=stride){
            const double Angle=Snapshot.ground_truth.heading_rad+AngleMin+static_cast<double>(i)*AngleIncrement;
            const double Range=Ranges[static_cast<int32>(i)];
            const airside::Vec2 End{p.x_m+Range*std::cos(Angle),p.y_m+Range*std::sin(Angle)};
            DrawDebugLine(GetWorld(),Position,ToWorld(End,100.0f),FColor(255,220,55),false,0.0f,0,2.0f);
        }
    }
}

void ARampLabWorldActor::Reconcile(const airside::SimulationSnapshot& Snapshot, float DeltaSeconds)
{
    const auto* GameInstance = GetGameInstance();
    const auto* PlaybackSubsystem = GameInstance == nullptr ? nullptr : GameInstance->GetSubsystem<URampLabSimulationSubsystem>();
    const float PresentationDeltaSeconds = DeltaSeconds * static_cast<float>(
        FMath::Max(1.0, PlaybackSubsystem == nullptr ? 1.0 : PlaybackSubsystem->GetPlaybackSpeed()));
    const bool bDemoAirport = Snapshot.airport_design.has_value()
        && Snapshot.airport_design->name == "RampLab Demo Airport";
    const bool bShowSurfaceRoutes = bDebugVisualization
        || FParse::Param(FCommandLine::Get(), TEXT("RampLabShowRoutes"));
    const double WorldTimeSeconds = GetWorld() == nullptr ? 0.0 : GetWorld()->GetTimeSeconds();
    const bool bDrawSurfaceRouteOverlayNow = bShowSurfaceRoutes
        && (LastSurfaceRouteDrawWallSeconds < 0.0 || WorldTimeSeconds - LastSurfaceRouteDrawWallSeconds >= 0.10);
    if (bDrawSurfaceRouteOverlayNow) LastSurfaceRouteDrawWallSeconds = WorldTimeSeconds;
    for (const auto& Road : Snapshot.roads) {
        if (UStaticMeshComponent* Mesh = RoadMeshes.FindRef(Road.id.value()).Get()) {
            const auto* Subsystem = GetGameInstance()->GetSubsystem<URampLabSimulationSubsystem>();
            UMaterialInstanceDynamic* PermissionMaterial = Road.crosses_runway ? RunwayCrossingRouteMaterial.Get()
                : Road.aircraft_allowed && !Road.ground_vehicle_allowed ? AircraftRouteMaterial.Get()
                : !Road.aircraft_allowed && Road.ground_vehicle_allowed ? GroundVehicleRouteMaterial.Get() : SharedRouteMaterial.Get();
            Mesh->SetMaterial(0, !Road.enabled ? RoadClosedMaterial.Get()
                : (Subsystem != nullptr && Subsystem->IsRoadOnSelectedRoute(Road.id.value()) ? ActiveRouteMaterial.Get() : PermissionMaterial));
        }
        if (UStaticMeshComponent* Barrier = ClosureBarriers.FindRef(Road.id.value()).Get()) {
            Barrier->SetHiddenInGame(Road.enabled);
        }
    }

    for (const auto& Gate : Snapshot.gates) {
        if (AStaticMeshActor* Actor = GateActors.FindRef(Gate.id.value()).Get()) {
            Actor->GetStaticMeshComponent()->SetMaterial(0, Gate.available ? GateOpenMaterial : GateOccupiedMaterial);
        }
        if (UTextRenderComponent* Label = GateLabels.FindRef(Gate.id.value()).Get()) {
            FString Occupant(TEXT("AVAILABLE"));
            if (Gate.occupying_aircraft) {
                const auto Aircraft = std::ranges::find(Snapshot.aircraft, *Gate.occupying_aircraft, &airside::AircraftSnapshot::id);
                Occupant = Aircraft == Snapshot.aircraft.end() ? TEXT("OCCUPIED") : UTF8_TO_TCHAR(Aircraft->flight_number.c_str());
            }
            Label->SetText(FText::FromString(FString::Printf(TEXT("%s  /  %s"), UTF8_TO_TCHAR(Gate.name.c_str()), *Occupant)));
        }
    }

    for (const auto& Aircraft : Snapshot.aircraft) {
        AStaticMeshActor* Actor = AircraftActors.FindRef(Aircraft.id.value()).Get();
        AStaticMeshActor* Wings = AircraftWingActors.FindRef(Aircraft.id.value()).Get();
        UTextRenderComponent* Label = AircraftLabels.FindRef(Aircraft.id.value()).Get();
        UInstancedStaticMeshComponent* CabinWindows = AircraftCabinWindows.FindRef(Aircraft.id.value()).Get();
        if (Actor == nullptr || Label == nullptr) continue;
        const bool bVisible = Aircraft.state != airside::AircraftState::Scheduled && Aircraft.state != airside::AircraftState::Departed;
        Actor->SetActorHiddenInGame(!bVisible);
        if (Wings != nullptr) Wings->SetActorHiddenInGame(!bVisible);
        if (CabinWindows != nullptr) CabinWindows->SetHiddenInGame(!bVisible);
        UProceduralMeshComponent* Contact = AircraftContactShadows.FindRef(Aircraft.id.value()).Get();
        if (Contact) Contact->SetHiddenInGame(!bVisible);
        TArray<AStaticMeshActor*>& Details = AircraftDetailActors.FindOrAdd(Aircraft.id.value());
        for (auto& DetailPart : Details) if (DetailPart) DetailPart->SetActorHiddenInGame(!bVisible);
        Label->SetVisibility(bVisible && bDebugVisualization);
        if (!bVisible) continue;

        const auto Gate = std::ranges::find(Snapshot.gates, Aircraft.assigned_gate, &airside::GateSnapshot::id);
        if (Gate == Snapshot.gates.end()) continue;
        const airside::Vec2 StandPosition = Aircraft.surface_position_m.value_or(
            airside::Vec2{Gate->position_m.x_m - 14.0, Gate->position_m.y_m});
        const UStaticMesh* CurrentAircraftMesh = Actor->GetStaticMeshComponent()->GetStaticMesh();
        const bool bUsesImportedAircraft = CurrentAircraftMesh != nullptr
            && CurrentAircraftMesh->GetPathName().StartsWith(TEXT("/Game/Goal53/"));
        // Imported static-aircraft FBXs use a ground pivot: their mesh minimum
        // is the tire contact plane. Match the synthetic apron, taxiway and
        // queue pavement surface height so the viewer does not visibly float
        // aircraft above the simulator-authored surface.
        const float AircraftGroundOffsetCm = bUsesImportedAircraft
            ? -CurrentAircraftMesh->GetBoundingBox().Min.Z + 8.0f : 430.0f;
        const FVector TargetPosition = ToWorld(StandPosition, AircraftGroundOffsetCm);
        // Parked snapshots do not carry a heading. Use the terminal tangent
        // of the authored stand access edge for the visual pose only. Moving
        // aircraft continue to use the simulator's reported heading.
        double VisualHeading = Aircraft.surface_heading_rad;
        if ((Aircraft.surface_state == "ParkedAtGate" || Aircraft.surface_state == "ReadyForPushback")
            && Snapshot.airport_design.has_value()
            && std::hypot(StandPosition.x_m - Gate->position_m.x_m,
                StandPosition.y_m - Gate->position_m.y_m) < 1.0) {
            const auto& Stands = Snapshot.airport_design->stands;
            const auto Stand = std::ranges::find(Stands, Aircraft.assigned_gate, &airside::AirportStandDesign::gate);
            if (Stand != Stands.end()) {
                const auto Road = std::ranges::find(Snapshot.roads, Stand->aircraft_access_edge, &airside::RoadEdgeSnapshot::id);
                if (Road != Snapshot.roads.end() && Road->centerline.size() >= 2) {
                    const auto& Points = Road->centerline;
                    const bool bDestination = Road->destination == Stand->node;
                    const bool bSource = Road->source == Stand->node;
                    if (bDestination || bSource) {
                        const auto& End = bDestination ? Points.back() : Points.front();
                        for (std::size_t Offset = 1; Offset < Points.size(); ++Offset) {
                            const auto& Previous = bDestination ? Points[Points.size() - 1 - Offset] : Points[Offset];
                            const double DX = End.x_m - Previous.x_m, DY = End.y_m - Previous.y_m;
                            if (DX * DX + DY * DY > 1e-6) {
                                VisualHeading = std::atan2(DY, DX);
                                break;
                            }
                        }
                    }
                }
            }
        }
        const airside::Vec2 HeadingPoint{
            StandPosition.x_m + std::cos(VisualHeading),
            StandPosition.y_m + std::sin(VisualHeading)};
        const FVector WorldForward = ToWorld(HeadingPoint) - ToWorld(StandPosition);
        const float TargetYaw = FMath::RadiansToDegrees(FMath::Atan2(WorldForward.Y, WorldForward.X));
        const bool bTaxiing = Aircraft.surface_state == "Taxiing" || Aircraft.surface_state == "TaxiingToGate";
        const int64 SnapshotSecond = Snapshot.simulation_time.count();
        const double PlaybackSeconds = PlaybackSubsystem == nullptr
            ? static_cast<double>(SnapshotSecond) : PlaybackSubsystem->GetPresentationPlaybackSeconds();
        FAircraftPresentationPose* ExistingPose = AircraftPresentationPoses.Find(Aircraft.id.value());
        if (ExistingPose == nullptr) {
            FAircraftPresentationPose Initial;
            Initial.PreviousPosition = Initial.CurrentPosition = TargetPosition;
            Initial.PreviousYaw = Initial.CurrentYaw = TargetYaw;
            Initial.PreviousSecond = Initial.CurrentSecond = SnapshotSecond;
            ExistingPose = &AircraftPresentationPoses.Add(Aircraft.id.value(), Initial);
        }
        auto& Pose = *ExistingPose;
        if (SnapshotSecond != Pose.CurrentSecond) {
            const int64 Elapsed = SnapshotSecond - Pose.CurrentSecond;
            // Interpolate between two confirmed snapshots with one sample of
            // presentation latency. Never predict across a seek or a long gap.
            if (bTaxiing && Elapsed > 0 && Elapsed <= 2
                && FVector::Dist2D(Pose.CurrentPosition, TargetPosition) <= 5000.0 * Elapsed) {
                Pose.PreviousPosition = Pose.CurrentPosition;
                Pose.PreviousYaw = Pose.CurrentYaw;
                Pose.PreviousSecond = Pose.CurrentSecond;
            } else {
                Pose.PreviousPosition = TargetPosition;
                Pose.PreviousYaw = TargetYaw;
                Pose.PreviousSecond = SnapshotSecond;
            }
            Pose.CurrentSecond = SnapshotSecond;
        }
        Pose.CurrentPosition = TargetPosition;
        Pose.CurrentYaw = TargetYaw;
        const double Interval = static_cast<double>(Pose.CurrentSecond - Pose.PreviousSecond);
        const float Alpha = Interval > 0.0 ? static_cast<float>(FMath::Clamp(
            (PlaybackSeconds - static_cast<double>(Pose.CurrentSecond)) / Interval, 0.0, 1.0)) : 1.0f;
        const FVector Position = FMath::Lerp(Pose.PreviousPosition, Pose.CurrentPosition, Alpha);
        const float WorldYaw = Pose.PreviousYaw
            + FMath::FindDeltaAngleDegrees(Pose.PreviousYaw, Pose.CurrentYaw) * Alpha;
        const FRotator PlanRotation(0.0f, WorldYaw, 0.0f);
        const FRotator FuselageTarget = PlanRotation;
        // StaticMeshActor's mesh is its root. Apply the FBX axis correction
        // to each rendered pose, and interpolate in simulator heading space.
        const FQuat MeshAlignment = bUsesImportedAircraft
            ? FRotator(0.0f, -90.0f, 0.0f).Quaternion() : FQuat::Identity;
        const FRotator CurrentFuselageRotation =
            (Actor->GetActorQuat() * MeshAlignment.Inverse()).Rotator();
        const FRotator FuselageRotation = FMath::RInterpTo(
            CurrentFuselageRotation, FuselageTarget, PresentationDeltaSeconds, 4.0f);
        Actor->SetActorLocation(Position);
        Actor->SetActorRotation(FuselageRotation.Quaternion() * MeshAlignment);
        if (Contact) {
            FVector GroundPosition = ToWorld(StandPosition, 9.5f);
            GroundPosition.X = Position.X;
            GroundPosition.Y = Position.Y;
            Contact->SetWorldTransform(FTransform(FuselageRotation, GroundPosition, FVector::OneVector));
        }
        if (Wings != nullptr) {
            Wings->SetActorLocation(Position - FVector(0.0f, 0.0f, 105.0f));
            Wings->SetActorRotation(FMath::RInterpTo(Wings->GetActorRotation(), PlanRotation, PresentationDeltaSeconds, 4.0f));
        }
        if (CabinWindows != nullptr)
            CabinWindows->SetWorldTransform(FTransform(FuselageRotation, Position, FVector::OneVector));
        if (Wings == nullptr || CabinWindows == nullptr) continue;
        auto SetAircraftPart = [&Details, &Position, PresentationDeltaSeconds](int32 Index, FVector Offset, FRotator Rotation) {
            if (Details.IsValidIndex(Index) && Details[Index]) {
                Details[Index]->SetActorLocation(Position + Offset);
                Details[Index]->SetActorRotation(FMath::RInterpTo(Details[Index]->GetActorRotation(), Rotation, PresentationDeltaSeconds, 4.0f));
            }
        };
        const FVector TailOffset = PlanRotation.RotateVector(FVector(-1350.0f, 0.0f, 20.0f));
        SetAircraftPart(0, TailOffset + FVector(0.0f, 0.0f, -30.0f), PlanRotation);
        SetAircraftPart(1, TailOffset + FVector(0.0f, 0.0f, 180.0f), PlanRotation);
        const FRotator EngineRotation(90.0f, WorldYaw, 0.0f);
        constexpr float EngineX = 170.0f;
        constexpr float EngineOffsetY = 690.0f;
        constexpr float EngineOffsetZ = -195.0f;
        SetAircraftPart(2, PlanRotation.RotateVector(FVector(EngineX, -EngineOffsetY, EngineOffsetZ)), EngineRotation);
        SetAircraftPart(3, PlanRotation.RotateVector(FVector(EngineX, EngineOffsetY, EngineOffsetZ)), EngineRotation);
        SetAircraftPart(4, PlanRotation.RotateVector(FVector(1580.0f, 0.0f, 0.0f)), EngineRotation);
        SetAircraftPart(5, PlanRotation.RotateVector(FVector(-1580.0f, 0.0f, 0.0f)), FRotator(90.0f, WorldYaw + 180.0f, 0.0f));
        const FVector MainGearLeft(-180.0f, -300.0f, -408.0f);
        const FVector MainGearRight(-180.0f, 300.0f, -408.0f);
        const FVector NoseGear(980.0f, 0.0f, -408.0f);
        SetAircraftPart(6, PlanRotation.RotateVector(MainGearLeft), FRotator(0.0f, WorldYaw, 90.0f));
        SetAircraftPart(7, PlanRotation.RotateVector(MainGearRight), FRotator(0.0f, WorldYaw, 90.0f));
        SetAircraftPart(8, PlanRotation.RotateVector(NoseGear), FRotator(0.0f, WorldYaw, 90.0f));
        SetAircraftPart(9, PlanRotation.RotateVector(FVector(MainGearLeft.X, MainGearLeft.Y, -238.0f)), PlanRotation);
        SetAircraftPart(10, PlanRotation.RotateVector(FVector(MainGearRight.X, MainGearRight.Y, -238.0f)), PlanRotation);
        SetAircraftPart(11, PlanRotation.RotateVector(FVector(NoseGear.X, NoseGear.Y, -265.0f)), PlanRotation);
        for (int32 Side = 0; Side < 2; ++Side) {
            const float SideSign = Side == 0 ? -1.0f : 1.0f;
            SetAircraftPart(12 + Side, PlanRotation.RotateVector(FVector(1260.0f, SideSign * 164.0f, 76.0f)), PlanRotation);
            SetAircraftPart(14 + Side, PlanRotation.RotateVector(FVector(-80.0f, SideSign * 164.0f, -42.0f)), PlanRotation);
        }
        Label->SetWorldLocation(Position + FVector(0.0f, 0.0f, 1350.0f));
        const FString SurfaceState = Aircraft.surface_state.empty() ? AircraftStateText(Aircraft.state)
            : UTF8_TO_TCHAR(Aircraft.surface_state.c_str());
        Label->SetText(FText::FromString(FString::Printf(TEXT("%s  /  %s"),
            UTF8_TO_TCHAR(Aircraft.flight_number.c_str()), *SurfaceState)));
        if (Aircraft.surface_route.size() > 1 && bDrawSurfaceRouteOverlayNow) {
            const FColor RouteColor = Aircraft.surface_state == "WaitingForTraffic" ? FColor::Yellow : FColor::Cyan;
            for (std::size_t RouteIndex = 1; RouteIndex < Aircraft.surface_route.size(); ++RouteIndex) {
                const auto FromNode = std::ranges::find(Snapshot.road_nodes, Aircraft.surface_route[RouteIndex - 1], &airside::RoadNodeSnapshot::id);
                const auto ToNode = std::ranges::find(Snapshot.road_nodes, Aircraft.surface_route[RouteIndex], &airside::RoadNodeSnapshot::id);
                if (FromNode != Snapshot.road_nodes.end() && ToNode != Snapshot.road_nodes.end())
                    DrawDebugLine(GetWorld(), ToWorld(FromNode->position_m, 20.0f), ToWorld(ToNode->position_m, 20.0f), RouteColor, false, 0.15f, 0, 8.0f);
            }
        }
        // Operational state belongs in labels and the debug view. Keep the
        // presentation aircraft livery stable as the simulator state changes.
        if (Actor->GetStaticMeshComponent()->GetStaticMesh() == nullptr
            || Actor->GetStaticMeshComponent()->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/RampLab/")))
            Actor->GetStaticMeshComponent()->SetMaterial(0, AircraftMaterial);
        Wings->GetStaticMeshComponent()->SetMaterial(0, AircraftMaterial);
        for (int32 PartIndex = 0; PartIndex < Details.Num(); ++PartIndex) {
            if (!Details[PartIndex]) continue;
            UMaterialInterface* PartMaterial = AircraftMaterial;
            if (PartIndex >= 6 && PartIndex < 12) PartMaterial = AircraftGearMaterial.Get();
            else if (PartIndex == 1 || PartIndex == 13 || PartIndex == 15) PartMaterial = AircraftAccentMaterial.Get();
            else if (PartIndex == 2 || PartIndex == 3) PartMaterial = AircraftEngineMaterial.Get();
            else if (PartIndex == 12 || PartIndex == 14) PartMaterial = AircraftGlassMaterial.Get();
            Details[PartIndex]->GetStaticMeshComponent()->SetMaterial(0, PartMaterial);
        }
    }

    const double PresentationPlaybackSeconds = PlaybackSubsystem == nullptr
        ? static_cast<double>(Snapshot.simulation_time.count()) : PlaybackSubsystem->GetPresentationPlaybackSeconds();
    for (const auto& Vehicle : Snapshot.vehicles) {
        AStaticMeshActor* Actor = VehicleActors.FindRef(Vehicle.id.value()).Get();
        AStaticMeshActor* Detail = VehicleDetailActors.FindRef(Vehicle.id.value()).Get();
        UTextRenderComponent* Label = VehicleLabels.FindRef(Vehicle.id.value()).Get();
        if (Actor == nullptr || Label == nullptr) continue;

        airside::Vec2 PositionMeters{};
        bool bFound = false;
        TOptional<float> TargetYaw;
        if (Vehicle.observed_position_m) {
            PositionMeters = *Vehicle.observed_position_m;
            bFound = true;
        } else if (Vehicle.journey) {
            if (const auto Sample = airside::visualization::sample_journey_at_seconds(*Vehicle.journey, Snapshot.road_nodes, PresentationPlaybackSeconds)) {
                PositionMeters = {Sample->position_m.x, Sample->position_m.y};
                const FVector Here = ToWorld(PositionMeters);
                const FVector Ahead = ToWorld({PositionMeters.x_m + Sample->direction.x, PositionMeters.y_m + Sample->direction.y});
                const FVector Direction = Ahead - Here;
                TargetYaw = FMath::RadiansToDegrees(FMath::Atan2(Direction.Y, Direction.X));
                bFound = true;
            }
        }
        if (!bFound) {
            if (const auto* Node = FindNode(Snapshot, Vehicle.current_node)) {
                PositionMeters = Node->position_m;
                bFound = true;
            }
        }
        if (!bFound) continue;

        bool bPresentationServicePosition = false;
        TOptional<airside::Vec2> ServiceFacingTarget;
        const airside::AircraftSnapshot* ServiceAircraft = nullptr;
        if (Vehicle.state == airside::VehicleState::Servicing && Vehicle.assigned_aircraft) {
            const auto Assigned = std::ranges::find(Snapshot.aircraft, *Vehicle.assigned_aircraft, &airside::AircraftSnapshot::id);
            if (Assigned != Snapshot.aircraft.end()) ServiceAircraft = &*Assigned;
        }
        if (ServiceAircraft == nullptr) {
            for (const auto& Candidate : Snapshot.aircraft) {
                const auto* ActiveTask = FindActiveAssignedService(
                    Snapshot, Candidate.id, Vehicle.type, Vehicle.id);
                if (ActiveTask != nullptr) {
                    ServiceAircraft = &Candidate;
                    break;
                }
            }
        }
        const bool bBaggageVehicle = Vehicle.type == airside::ServiceType::Baggage
            || Vehicle.type == airside::ServiceType::BaggageLoad;
        bool bBaggageServicePose = false;
        const airside::AircraftSnapshot* BaggageTarget = ServiceAircraft;
        // The autonomy fleet reports its live dispatch state separately from
        // the legacy service vehicle state.
        const bool bBaggageTraveling = Vehicle.fleet_status == "TravelingToAircraft"
            || (Vehicle.fleet_status.empty() && Vehicle.state == airside::VehicleState::TravelingToAircraft);
        const bool bBaggageServicing = Vehicle.fleet_status == "Servicing"
            || (Vehicle.fleet_status.empty() && Vehicle.state == airside::VehicleState::Servicing);
        if (bBaggageVehicle && BaggageTarget == nullptr && Vehicle.assigned_aircraft
            && bBaggageTraveling) {
            const auto Assigned = std::ranges::find(Snapshot.aircraft, *Vehicle.assigned_aircraft,
                &airside::AircraftSnapshot::id);
            if (Assigned != Snapshot.aircraft.end()) BaggageTarget = &*Assigned;
        }
        if (bBaggageVehicle && BaggageTarget != nullptr && IsDemoAirport(PlaybackSubsystem)
            && (bBaggageTraveling
                || (bBaggageServicing
                    && FindActiveAssignedService(Snapshot, BaggageTarget->id, Vehicle.type, Vehicle.id)))) {
            const auto Gate = std::ranges::find(Snapshot.gates, BaggageTarget->assigned_gate, &airside::GateSnapshot::id);
            const airside::Vec2 Center = BaggageTarget->surface_position_m.value_or(
                Gate == Snapshot.gates.end() ? airside::Vec2{} : Gate->position_m);
            const double Distance = std::hypot(PositionMeters.x_m - Center.x_m, PositionMeters.y_m - Center.y_m);
            // Map the logical stand node to a starboard cargo-side presentation
            // position. Blend only near the assigned stand; the C++ journey
            // remains the source of travel and the simulator owns all tasks.
            const double T = FMath::Clamp((55.0 - Distance) / 45.0, 0.0, 1.0);
            const double Weight = T * T * (3.0 - 2.0 * T);
            if (Weight > 0.0) {
                const double Heading = BaggageTarget->surface_heading_rad;
                const double ForwardX = std::cos(Heading), ForwardY = std::sin(Heading);
                constexpr double AlongMeters = 11.0, AcrossMeters = -10.0;
                PositionMeters.x_m += Weight * (Center.x_m + ForwardX * AlongMeters
                    - ForwardY * AcrossMeters - PositionMeters.x_m);
                PositionMeters.y_m += Weight * (Center.y_m + ForwardY * AlongMeters
                    + ForwardX * AcrossMeters - PositionMeters.y_m);
                const FVector Forward = ToWorld({Center.x_m + ForwardX, Center.y_m + ForwardY}) - ToWorld(Center);
                const float ServiceYaw = FMath::RadiansToDegrees(FMath::Atan2(Forward.Y, Forward.X));
                TargetYaw = TargetYaw.IsSet()
                    ? *TargetYaw + FMath::FindDeltaAngleDegrees(*TargetYaw, ServiceYaw) * static_cast<float>(Weight) : ServiceYaw;
                bPresentationServicePosition = true;
                bBaggageServicePose = true;
            }
        }
        if (ServiceAircraft != nullptr && !bBaggageVehicle) {
                const auto Gate = std::ranges::find(Snapshot.gates, ServiceAircraft->assigned_gate, &airside::GateSnapshot::id);
                const airside::Vec2 Center = ServiceAircraft->surface_position_m.value_or(
                    Gate == Snapshot.gates.end() ? airside::Vec2{} : Gate->position_m);
                const double Heading = ServiceAircraft->surface_heading_rad;
                const double ForwardX = std::cos(Heading), ForwardY = std::sin(Heading);
                const double SideX = -ForwardY, SideY = ForwardX;
                const double Along = Vehicle.type == airside::ServiceType::Fueling ? 5.0 : -8.0;
                // Keep the visual-only tanker beyond the regional jet's wing
                // silhouette so active fueling reads clearly from ramp cameras.
                const double Across = Vehicle.type == airside::ServiceType::Fueling ? 24.0 : -12.0;
                PositionMeters = {Center.x_m + ForwardX * Along + SideX * Across,
                    Center.y_m + ForwardY * Along + SideY * Across};
                ServiceFacingTarget = Center;
                bPresentationServicePosition = true;
        }

        const double Heading = Vehicle.observed_heading_rad.value_or(0.0);
        if (bPresentationServicePosition && ServiceFacingTarget) {
            TargetYaw = FMath::RadiansToDegrees(FMath::Atan2(
                ToWorld(ServiceFacingTarget.GetValue()).Y - ToWorld(PositionMeters).Y,
                ToWorld(ServiceFacingTarget.GetValue()).X - ToWorld(PositionMeters).X));
        }
        const FVector VehicleForward = ToWorld({PositionMeters.x_m + std::cos(Heading), PositionMeters.y_m + std::sin(Heading)})
            - ToWorld(PositionMeters);
        if (!bPresentationServicePosition && (!Vehicle.journey || Vehicle.observed_heading_rad))
            TargetYaw = FMath::RadiansToDegrees(FMath::Atan2(VehicleForward.Y, VehicleForward.X));

        const UStaticMesh* CurrentVehicleMesh = Actor->GetStaticMeshComponent()->GetStaticMesh();
        const bool bUsesImportedVehicle = CurrentVehicleMesh != nullptr
            && CurrentVehicleMesh->GetPathName().StartsWith(TEXT("/Game/Goal53/"));
        const bool bOriginalRampLabTractor = CurrentVehicleMesh != nullptr
            && (CurrentVehicleMesh->GetPathName().EndsWith(TEXT("SM_RampLabBaggageTractor"))
                || CurrentVehicleMesh->GetPathName().EndsWith(TEXT("SM_RampLabBaggageTractor_Variant1")));
        const bool bTevyVehicle = CurrentVehicleMesh != nullptr
            && CurrentVehicleMesh->GetPathName().Contains(TEXT("SM_TevyBaggageTractor"));
        const float VehicleGroundOffsetCm = bTevyVehicle
            ? 4.0f : bOriginalRampLabTractor
                ? -CurrentVehicleMesh->GetBoundingBox().Min.Z + 4.0f
            : (bUsesImportedVehicle ? -CurrentVehicleMesh->GetBoundingBox().Min.Z + 22.0f : 85.0f);
        const FVector Position = ToWorld(PositionMeters, VehicleGroundOffsetCm);
        const FVector RenderPosition = Actor->GetActorLocation().IsNearlyZero()
            ? Position : FMath::VInterpTo(Actor->GetActorLocation(), Position, PresentationDeltaSeconds, 5.0f);
        Actor->SetActorLocation(RenderPosition);
        FRotator Smooth = Actor->GetActorRotation();
        if (TargetYaw) {
            Smooth = FMath::RInterpTo(Smooth, FRotator(0.0f, *TargetYaw, 0.0f), PresentationDeltaSeconds, 5.0f);
            Actor->SetActorRotation(Smooth);
        }
        const auto RollingWheelTransform = [](const FQuat& BaseRotation, const FVector& Origin,
                const FVector& LocalOffset, float Degrees) {
            const FVector Location = Origin + BaseRotation.RotateVector(LocalOffset);
            const FQuat Spin(FVector::RightVector, FMath::DegreesToRadians(Degrees));
            return FTransform(BaseRotation * Spin, Location, FVector::OneVector);
        };
        if (bTevyVehicle) {
            float& RollDegrees = BaggageVehicleWheelRollDegrees.FindOrAdd(Vehicle.id.value());
            if (const FVector* Previous = BaggageVehiclePreviousRenderedPositions.Find(Vehicle.id.value())) {
                const float TravelCm = FVector::Dist2D(*Previous, RenderPosition);
                if (TravelCm <= 2500.0f)
                    RollDegrees -= TravelCm / 31.2f * (180.0f / PI);
            }
            BaggageVehiclePreviousRenderedPositions.Add(Vehicle.id.value(), RenderPosition);
            const FQuat VehicleYaw = Smooth.Quaternion();
            if (TArray<UInstancedStaticMeshComponent*>* Wheels = VehicleWheelComponents.Find(Vehicle.id.value())) {
                const FVector TractorOffsets[] = {
                    FVector(100.0f, 60.0f, 30.0f), FVector(100.0f, -60.0f, 30.0f),
                    FVector(-78.0f, 60.0f, 30.0f), FVector(-78.0f, -60.0f, 30.0f)};
                const int32 GroupOffsets[2][2] = {{0, 2}, {1, 3}};
                for (int32 Group = 0; Group < 2; ++Group) {
                    if (!Wheels->IsValidIndex(Group) || !(*Wheels)[Group]) continue;
                    TArray<FTransform, TInlineAllocator<2>> Transforms;
                    for (int32 Axle = 0; Axle < 2; ++Axle)
                        Transforms.Add(RollingWheelTransform(VehicleYaw, RenderPosition,
                            TractorOffsets[GroupOffsets[Group][Axle]], RollDegrees));
                    (*Wheels)[Group]->BatchUpdateInstancesTransforms(0, Transforms, true, true, true);
                    (*Wheels)[Group]->SetHiddenInGame(false);
                }
            }
        }
        if (TArray<AStaticMeshActor*>* Carts = VehicleCartActors.Find(Vehicle.id.value())) {
            // These are mesh-local drawbar and receiver attachment points from
            // the project-owned GSE source: tractor rear eye x=-1.68 m,
            // trailer front drawbar x=+1.57 m, and rear receiver x=-1.42 m.
            // Place each cart from those authored coupling points so the
            // snapshot-driven tug and its presentation-only train read as a
            // connected assembly without changing simulator transforms.
            constexpr float TractorRearCouplingX = -168.0f;
            constexpr float TrailerDrawbarCouplingX = 157.0f;
            constexpr float TrailerReceiverCouplingX = -142.0f;
            constexpr float TractorToFirstTrailerCm =
                TractorRearCouplingX - TrailerDrawbarCouplingX;
            constexpr float TrailerToTrailerSpacingCm =
                TrailerReceiverCouplingX - TrailerDrawbarCouplingX;
            // Keep a bounded history of the tractor's rendered, snapshot-driven
            // path. Trailer transforms sample this path at their coupling
            // distances, so they articulate through turns without inventing
            // simulator movement or operational decisions in the viewer.
            TArray<FVector>& Trail = BaggageVehicleTrails.FindOrAdd(Vehicle.id.value());
            bool bTrailAdvanced = false;
            bool bSimulatorTrailUsed = false;
            if (!bBaggageServicePose && Vehicle.journey && !Vehicle.journey->segments.empty()) {
                const auto RouteSample = airside::visualization::sample_journey_at_seconds(
                    *Vehicle.journey, Snapshot.road_nodes, PresentationPlaybackSeconds);
                if (RouteSample) {
                    TArray<FVector> RouteTrail;
                    const auto AppendRoutePoint = [&RouteTrail](const FVector& Point) {
                        if (RouteTrail.IsEmpty()
                            || FVector::DistSquared2D(RouteTrail.Last(), Point) >= 1.0f)
                            RouteTrail.Add(Point);
                    };
                    for (std::size_t SegmentIndex = 0;
                            SegmentIndex <= RouteSample->segment_index
                                && SegmentIndex < Vehicle.journey->segments.size();
                            ++SegmentIndex) {
                        const auto& Segment = Vehicle.journey->segments[SegmentIndex];
                        const auto* FromNode = FindNode(Snapshot, Segment.from);
                        const auto* ToNode = FindNode(Snapshot, Segment.to);
                        if (FromNode == nullptr || ToNode == nullptr) continue;
                        AppendRoutePoint(ToWorld(FromNode->position_m));
                        if (SegmentIndex < RouteSample->segment_index) {
                            AppendRoutePoint(ToWorld(ToNode->position_m));
                        } else {
                            AppendRoutePoint(ToWorld({
                                RouteSample->position_m.x,
                                RouteSample->position_m.y}));
                        }
                    }
                    if (RouteTrail.Num() >= 2) {
                        const FVector RenderOffset = RenderPosition - RouteTrail.Last();
                        for (FVector& Point : RouteTrail) Point += RenderOffset;
                        Trail = MoveTemp(RouteTrail);
                        bTrailAdvanced = true;
                        bSimulatorTrailUsed = true;
                    }
                }
            }
            if (!bSimulatorTrailUsed && Trail.IsEmpty()) {
                const FVector Forward = Smooth.Vector();
                for (int32 Step = 48; Step >= 0; --Step)
                    Trail.Add(RenderPosition - Forward * (Step * 25.0f));
                bTrailAdvanced = true;
            } else if (!bSimulatorTrailUsed
                && FVector::Dist2D(Trail.Last(), RenderPosition) >= 25.0f) {
                const float JumpDistance = FVector::Dist2D(Trail.Last(), RenderPosition);
                if (JumpDistance > 2500.0f) {
                    Trail.Reset();
                    const FVector Forward = Smooth.Vector();
                    for (int32 Step = 48; Step >= 0; --Step)
                        Trail.Add(RenderPosition - Forward * (Step * 25.0f));
                } else {
                    Trail.Add(RenderPosition);
                }
                bTrailAdvanced = true;
            }
            // Bound history by distance traveled along the route, not the
            // straight-line chord between its endpoints. Curves and loops can
            // bring those endpoints close together while retaining stale
            // samples that make the rendered trailers fold or face backward.
            float TrailLengthCm = 0.0f;
            for (int32 Index = 1; Index < Trail.Num(); ++Index)
                TrailLengthCm += FVector::Dist2D(Trail[Index - 1], Trail[Index]);
            while (Trail.Num() > 2 && TrailLengthCm > 1400.0f) {
                TrailLengthCm -= FVector::Dist2D(Trail[0], Trail[1]);
                Trail.RemoveAt(0, 1, EAllowShrinking::No);
            }
            TArray<FVector>& PreviousCartPositions = BaggageCartPreviousRenderedPositions.FindOrAdd(Vehicle.id.value());
            TArray<float>& CartRollDegrees = BaggageCartWheelRollDegrees.FindOrAdd(Vehicle.id.value());
            if (PreviousCartPositions.Num() != Carts->Num()) {
                PreviousCartPositions.Init(FVector::ZeroVector, Carts->Num());
                CartRollDegrees.Init(0.0f, Carts->Num());
            }
            const float VehicleGroundPlaneZ = Position.Z - VehicleGroundOffsetCm;
            FVector ParentHitchPosition = RenderPosition
                + Smooth.RotateVector(FVector(TractorRearCouplingX, 0.0f, 0.0f));
            if (!Carts->IsEmpty() && (*Carts)[0] != nullptr) {
                const UStaticMesh* FirstCartMesh = (*Carts)[0]->GetStaticMeshComponent()->GetStaticMesh();
                const float FirstCartGroundOffsetCm = bTevyVehicle ? 4.0f
                    : (FirstCartMesh != nullptr ? -FirstCartMesh->GetBoundingBox().Min.Z : 0.0f) + 4.0f;
                ParentHitchPosition.Z = VehicleGroundPlaneZ + FirstCartGroundOffsetCm;
            }
            float ParentHitchYaw = Smooth.Yaw;
            for (int32 CartIndex = 0; CartIndex < Carts->Num(); ++CartIndex) {
                AStaticMeshActor* Cart = (*Carts)[CartIndex];
                if (Cart == nullptr) continue;
                const float DistanceBehindCm = -TractorToFirstTrailerCm
                    - CartIndex * TrailerToTrailerSpacingCm;
                FVector SampledPathPosition;
                float SampledPathYaw = ParentHitchYaw;
                const bool bHasTrailPose = SampleBaggageTrailPose(
                    Trail, DistanceBehindCm, SampledPathPosition, SampledPathYaw);
                const float RequestedArticulationDegrees = bHasTrailPose
                    ? FMath::FindDeltaAngleDegrees(ParentHitchYaw, SampledPathYaw) : 0.0f;
                // Keep every project-owned trailer physically connected to the
                // preceding hitch. The old independent path samples could
                // exceed the drawbar limit during a tight turn or service
                // reassignment and then snap the entire visual history back to
                // the tractor. Constrain each visual joint instead; the tractor
                // pose and all operational movement still come from simulator
                // snapshots, while cart origins are derived from the authored
                // couplings and the recorded tractor path.
                constexpr float MaximumBaggageTrailerArticulationDegrees = 50.0f;
                const float ArticulationDegrees = FMath::Clamp(RequestedArticulationDegrees,
                    -MaximumBaggageTrailerArticulationDegrees,
                    MaximumBaggageTrailerArticulationDegrees);
                const float CartPathYaw = ParentHitchYaw + ArticulationDegrees;
                const FQuat CartRotation = FRotator(0.0f, CartPathYaw, 0.0f).Quaternion();
                const FVector DrawbarOffset = CartRotation.RotateVector(
                    FVector(TrailerDrawbarCouplingX, 0.0f, 0.0f));
                FVector CartPathPosition = ParentHitchPosition - DrawbarOffset;
                const UStaticMesh* CartMesh = Cart->GetStaticMeshComponent()->GetStaticMesh();
                const float CartGroundOffsetCm = bTevyVehicle ? 4.0f
                    : (CartMesh != nullptr ? -CartMesh->GetBoundingBox().Min.Z : 0.0f) + 4.0f;
                CartPathPosition.Z = VehicleGroundPlaneZ + CartGroundOffsetCm;
                if (bHasTrailPose && FMath::Abs(RequestedArticulationDegrees)
                    > MaximumBaggageTrailerArticulationDegrees) {
                    double& LastReportSeconds = BaggageVehicleArticulationLogSeconds.FindOrAdd(Vehicle.id.value());
                    if (RuntimeWallSeconds - LastReportSeconds >= 1.0) {
                        UE_LOG(LogRampLab, Display,
                            TEXT("Goal53 baggage trailer articulation constrained: vehicle_id=%u cart_index=%d sim_seconds=%.2f requested_degrees=%.2f rendered_degrees=%.2f"),
                            Vehicle.id.value(), CartIndex,
                            static_cast<double>(Snapshot.simulation_time.count()),
                            RequestedArticulationDegrees, ArticulationDegrees);
                        LastReportSeconds = RuntimeWallSeconds;
                    }
                }
                Cart->SetActorLocation(CartPathPosition);
                Cart->SetActorRotation(FRotator(0.0f, CartPathYaw, 0.0f));
                ParentHitchPosition = CartPathPosition
                    + CartRotation.RotateVector(FVector(TrailerReceiverCouplingX, 0.0f, 0.0f));
                ParentHitchYaw = CartPathYaw;
                if (bTevyVehicle) {
                    const float TravelCm = PreviousCartPositions[CartIndex].IsNearlyZero()
                        ? 0.0f : FVector::Dist2D(PreviousCartPositions[CartIndex], CartPathPosition);
                    if (TravelCm <= 2500.0f)
                        CartRollDegrees[CartIndex] -= TravelCm / 20.6f * (180.0f / PI);
                    PreviousCartPositions[CartIndex] = CartPathPosition;
                    if (TArray<UInstancedStaticMeshComponent*>* Wheels = VehicleWheelComponents.Find(Vehicle.id.value())) {
                        const FVector CartOffsets[] = {
                            FVector(85.0f, 55.7f, 20.0f), FVector(85.0f, -55.7f, 20.0f),
                            FVector(-85.0f, 55.7f, 20.0f), FVector(-85.0f, -55.7f, 20.0f)};
                        const FQuat CartYaw = FRotator(0.0f, CartPathYaw, 0.0f).Quaternion();
                        for (int32 Group = 0; Group < 2; ++Group) {
                            const int32 ComponentIndex = Group + 2;
                            if (!Wheels->IsValidIndex(ComponentIndex) || !(*Wheels)[ComponentIndex]) continue;
                            const int32 Side = Group == 0 ? 0 : 1;
                            const int32 InstanceOffset = CartIndex * 2;
                            TArray<FTransform, TInlineAllocator<2>> Transforms;
                            Transforms.Add(RollingWheelTransform(CartYaw, CartPathPosition,
                                CartOffsets[Side], CartRollDegrees[CartIndex]));
                            Transforms.Add(RollingWheelTransform(CartYaw, CartPathPosition,
                                CartOffsets[Side + 2], CartRollDegrees[CartIndex]));
                            (*Wheels)[ComponentIndex]->BatchUpdateInstancesTransforms(
                                InstanceOffset, Transforms, true, true, true);
                            (*Wheels)[ComponentIndex]->SetHiddenInGame(false);
                        }
                    }
                }
            }
        }
        if (Detail != nullptr) {
            const bool bFuelVehicle = Vehicle.type == airside::ServiceType::Fueling;
            const FVector RearOrTank = bFuelVehicle ? RenderPosition + FVector(0.0f, 0.0f, 135.0f)
                : RenderPosition + Smooth.RotateVector(FVector(-360.0f, 0.0f, 10.0f));
            Detail->SetActorLocation(RearOrTank);
            Detail->SetActorRotation(bFuelVehicle ? FRotator(90.0f, Smooth.Yaw, 0.0f) : Smooth);
            TArray<AStaticMeshActor*>& Accessories = VehicleAccessoryActors.FindOrAdd(Vehicle.id.value());
            const FVector Cab = RenderPosition + Smooth.RotateVector(FVector(90.0f, 0.0f, 105.0f));
            const FVector Glass = RenderPosition + Smooth.RotateVector(FVector(165.0f, 0.0f, 130.0f));
            if (Accessories.IsValidIndex(0) && Accessories[0]) { Accessories[0]->SetActorLocation(Cab); Accessories[0]->SetActorRotation(Smooth); }
            if (Accessories.IsValidIndex(1) && Accessories[1]) { Accessories[1]->SetActorLocation(Glass); Accessories[1]->SetActorRotation(Smooth); }
            for (int32 Wheel = 0; Wheel < 4; ++Wheel) {
                if (!Accessories.IsValidIndex(Wheel + 2) || !Accessories[Wheel + 2]) continue;
                const float Longitudinal = Wheel < 2 ? 215.0f : -205.0f;
                const float Lateral = (Wheel % 2 == 0 ? -1.0f : 1.0f) * 120.0f;
                Accessories[Wheel + 2]->SetActorLocation(RenderPosition + Smooth.RotateVector(FVector(Longitudinal, Lateral, -64.0f)));
                Accessories[Wheel + 2]->SetActorRotation(FRotator(90.0f, Smooth.Yaw, 0.0f));
            }
            if (bFuelVehicle) {
                for (int32 SideIndex = 0; SideIndex < 2; ++SideIndex) {
                    const int32 Index = SideIndex + 6;
                    if (!Accessories.IsValidIndex(Index) || !Accessories[Index]) continue;
                    const float Side = SideIndex == 0 ? -145.0f : 145.0f;
                    Accessories[Index]->SetActorLocation(RearOrTank + Smooth.RotateVector(FVector(0.0f, Side, 0.0f)));
                    Accessories[Index]->SetActorRotation(Smooth);
                }
            } else for (int32 Wheel = 0; Wheel < 2; ++Wheel) {
                const int32 Index = Wheel + 6;
                if (!Accessories.IsValidIndex(Index) || !Accessories[Index]) continue;
                const float Side = Wheel == 0 ? -85.0f : 85.0f;
                Accessories[Index]->SetActorLocation(RenderPosition + Smooth.RotateVector(FVector(-490.0f, Side, -60.0f)));
                Accessories[Index]->SetActorRotation(FRotator(90.0f, Smooth.Yaw, 0.0f));
            }
        }

        TArray<AStaticMeshActor*>& HoseSegments = VehicleServiceHoseActors.FindOrAdd(Vehicle.id.value());
        const bool bHasActiveFuelTask = Vehicle.type == airside::ServiceType::Fueling
            && ServiceAircraft != nullptr
            && FindActiveAssignedService(Snapshot, ServiceAircraft->id,
                airside::ServiceType::Fueling, Vehicle.id) != nullptr;
        AStaticMeshActor* ServiceAircraftActor = bHasActiveFuelTask
            ? AircraftActors.FindRef(ServiceAircraft->id.value()).Get() : nullptr;
        if (ServiceAircraftActor != nullptr) {
            constexpr int32 HoseSegmentCount = 12;
            const bool bCreatingHoseSegments = HoseSegments.Num() < HoseSegmentCount;
            while (HoseSegments.Num() < HoseSegmentCount) {
                AStaticMeshActor* Segment = CreateMirrorActor(TEXT("FuelHose"), Vehicle.id.value(), CylinderMesh);
                Segment->GetStaticMeshComponent()->SetMaterial(0, FuelHoseMaterial);
                HoseSegments.Add(Segment);
            }
            if (bCreatingHoseSegments) {
                UE_LOG(LogRampLab, Display,
                    TEXT("Goal 52 fuel hose visual active: vehicle_id=%u aircraft=%s"),
                    Vehicle.id.value(), UTF8_TO_TCHAR(ServiceAircraft->flight_number.c_str()));
            }

            const FTransform AircraftTransform = ServiceAircraftActor->GetActorTransform();
            const FVector AircraftLocalVehicle = AircraftTransform.InverseTransformPosition(RenderPosition);
            const float AircraftSide = AircraftLocalVehicle.Y >= 0.0f ? 1.0f : -1.0f;
            const FVector TruckCoupling = RenderPosition + Smooth.RotateVector(FVector(-110.0f, -145.0f, 128.0f));
            const FVector TruckHoseLow = RenderPosition + Smooth.RotateVector(FVector(90.0f, -145.0f, 72.0f));
            const FVector AircraftCoupling = AircraftTransform.TransformPosition(
                FVector(-80.0f, AircraftSide * 620.0f, -155.0f));
            const FVector Span = AircraftCoupling - TruckHoseLow;
            FVector ControlTowardAircraft = AircraftCoupling - Span.GetSafeNormal() * 180.0f;
            FVector ControlTowardGround = TruckHoseLow;
            const float HoseSurfaceZ = RenderPosition.Z + CurrentVehicleMesh->GetBoundingBox().Min.Z + 12.0f;
            ControlTowardGround.Z = HoseSurfaceZ;
            ControlTowardAircraft.Z = HoseSurfaceZ;
            FVector HosePoints[HoseSegmentCount + 1];
            for (int32 PointIndex = 0; PointIndex <= HoseSegmentCount; ++PointIndex) {
                const float T = static_cast<float>(PointIndex) / HoseSegmentCount;
                const float OneMinusT = 1.0f - T;
                HosePoints[PointIndex] =
                    TruckCoupling * (OneMinusT * OneMinusT * OneMinusT)
                    + ControlTowardGround * (3.0f * OneMinusT * OneMinusT * T)
                    + ControlTowardAircraft * (3.0f * OneMinusT * T * T)
                    + AircraftCoupling * (T * T * T);
                HosePoints[PointIndex].Z = FMath::Max(HosePoints[PointIndex].Z, HoseSurfaceZ);
            }

            for (int32 SegmentIndex = 0; SegmentIndex < HoseSegmentCount; ++SegmentIndex) {
                AStaticMeshActor* Segment = HoseSegments[SegmentIndex];
                if (Segment == nullptr) continue;
                const FVector Delta = HosePoints[SegmentIndex + 1] - HosePoints[SegmentIndex];
                const float Length = Delta.Size();
                Segment->SetActorHiddenInGame(false);
                Segment->SetActorLocation((HosePoints[SegmentIndex] + HosePoints[SegmentIndex + 1]) * 0.5f);
                Segment->SetActorRotation(Length > KINDA_SMALL_NUMBER
                    ? FRotationMatrix::MakeFromZ(Delta / Length).Rotator() : FRotator::ZeroRotator);
                Segment->SetActorScale3D(FVector(0.065f, 0.065f, Length / 100.0f));
            }
        } else {
            for (AStaticMeshActor* Segment : HoseSegments)
                if (Segment != nullptr) Segment->SetActorHiddenInGame(true);
        }

        Label->SetWorldLocation(RenderPosition + FVector(0.0f, 0.0f, 240.0f));
        Label->SetText(FText::FromString(FString::Printf(
            TEXT("%s - %s"), UTF8_TO_TCHAR(Vehicle.name.c_str()),
            Vehicle.fleet_status.empty() ? *VehicleStateText(Vehicle.state) : UTF8_TO_TCHAR(Vehicle.fleet_status.c_str()))));
    }

    const FVector CameraLocation = CameraComponent->GetComponentLocation();
    for (const auto& Pair : RouteNodeLabels) if (Pair.Value) Pair.Value->SetWorldRotation((CameraLocation - Pair.Value->GetComponentLocation()).Rotation());
    for (const auto& Pair : GateLabels) if (Pair.Value) Pair.Value->SetWorldRotation((CameraLocation - Pair.Value->GetComponentLocation()).Rotation());
    for (const auto& Pair : AircraftLabels) if (Pair.Value) Pair.Value->SetWorldRotation((CameraLocation - Pair.Value->GetComponentLocation()).Rotation());
    for (const auto& Pair : VehicleLabels) if (Pair.Value) Pair.Value->SetWorldRotation((CameraLocation - Pair.Value->GetComponentLocation()).Rotation());
}

UStaticMeshComponent* ARampLabWorldActor::CreateMeshComponent(const FString& Prefix, uint32 Id, UStaticMesh* Mesh)
{
    auto* Component = NewObject<UStaticMeshComponent>(this, *FString::Printf(TEXT("%s_%u_G%u"), *Prefix, Id, TopologyGeneration));
    Component->SetupAttachment(SceneRoot);
    Component->SetMobility(EComponentMobility::Movable);
    Component->SetStaticMesh(Mesh);
    Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Component->RegisterComponent();
    return Component;
}

AStaticMeshActor* ARampLabWorldActor::CreateMirrorActor(const FString& Prefix, uint32 Id, UStaticMesh* Mesh)
{
    FActorSpawnParameters Parameters;
    Parameters.Name = *FString::Printf(TEXT("%s_%u_G%u_A%u"), *Prefix, Id, TopologyGeneration, ++MirrorActorSerial);
    auto* Actor = GetWorld()->SpawnActor<AStaticMeshActor>(FVector::ZeroVector, FRotator::ZeroRotator, Parameters);
    Actor->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
    Actor->GetStaticMeshComponent()->SetStaticMesh(Mesh);
    Actor->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    return Actor;
}

UTextRenderComponent* ARampLabWorldActor::CreateLabel(const FString& Prefix, uint32 Id)
{
    auto* Label = NewObject<UTextRenderComponent>(this, *FString::Printf(TEXT("%s_%u_G%u"), *Prefix, Id, TopologyGeneration));
    Label->SetupAttachment(SceneRoot);
    Label->SetHorizontalAlignment(EHorizTextAligment::EHTA_Center);
    Label->SetWorldSize(190.0f);
    Label->SetTextRenderColor(FColor::White);
    Label->SetWorldRotation(FRotator(0.0f, 0.0f, 0.0f));
    Label->SetVisibility(bDebugVisualization);
    Label->RegisterComponent();
    return Label;
}

UMaterialInstanceDynamic* ARampLabWorldActor::CreateMaterial(const FLinearColor& Color)
{
    auto* Material = UMaterialInstanceDynamic::Create(
        BaseMaterial != nullptr ? BaseMaterial : UMaterial::GetDefaultMaterial(MD_Surface), this);
    Material->SetVectorParameterValue(TEXT("Color"), Color);
    Material->SetVectorParameterValue(TEXT("BaseColor"), Color);
    return Material;
}

void ARampLabWorldActor::MaybeCapture()
{
    if (!bCaptureRun || RuntimeWallSeconds < 14.5 || GEngine == nullptr || GEngine->GameViewport == nullptr) return;
    auto* Subsystem = GetGameInstance()->GetSubsystem<URampLabSimulationSubsystem>();
    if (Subsystem == nullptr) return;

    const auto* AutonomySnapshot = Subsystem->GetAutonomySnapshot();
    const double Time = AutonomySnapshot != nullptr
        ? AutonomySnapshot->timestamp_s
        : static_cast<double>(Subsystem->GetPlaybackTime().count());
    if (Subsystem->GetScenarioName().Equals(TEXT("goal10_sensor_validation"), ESearchCase::IgnoreCase)) {
        if (CaptureStage >= 2 || Time < (CaptureStage == 0 ? 0.0 : 5.0)) return;
        Subsystem->SetCameraPreset(TEXT("Service Roads"));
        ApplyCameraPreset(TEXT("Service Roads"));
        if (const auto* CaptureSnapshot = Subsystem->GetSnapshot()) Reconcile(*CaptureSnapshot, 0.0f);
        const FString Directory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("Screenshots"), TEXT("RampLab"));
        IFileManager::Get().MakeDirectory(*Directory, true);
        const FString Name = CaptureStage == 0 ? TEXT("goal10-sensor-validation-start.png") : TEXT("goal10-sensor-validation-obstacle.png");
        const FString Filename = FPaths::Combine(Directory, Name);
        FScreenshotRequest::RequestScreenshot(Filename, true, false, false, FIntRect(), true);
        UE_LOG(LogRampLab, Display, TEXT("Goal 10 Unreal sensor capture saved: %s simulation_time=%.2f"), *Filename, Time);
        ++CaptureStage;
        if (CaptureStage == 2) CaptureExitCountdown = 2.0f;
        return;
    }
    struct FCapturePoint { const TCHAR* Scenario; int64 Time; const TCHAR* Name; const TCHAR* Camera; };
    const FCapturePoint Points[] = {
        {TEXT("baseline"), 0, TEXT("00-auburn-overview"), TEXT("Overview")},
        {TEXT("baseline"), 240, TEXT("01-baseline-operations"), TEXT("Ramp")},
        {TEXT("baseline"), 305, TEXT("02-road-closure"), TEXT("Service Roads")},
        {TEXT("baseline"), 900, TEXT("03-alternate-route"), TEXT("Service Roads")},
        {TEXT("baseline"), 3000, TEXT("04-baseline-results"), TEXT("Ramp")},
        {TEXT("high_capacity"), 2100, TEXT("05-high-capacity-comparison"), TEXT("Overview")},
        {TEXT("autonomy_tug"), 0, TEXT("06-autonomy-depot-route"), TEXT("Service Roads")},
        {TEXT("autonomy_tug"), 20, TEXT("07-autonomy-sensors-obstacles"), TEXT("Service Roads")},
        {TEXT("autonomy_tug"), 66, TEXT("08-autonomy-gate-a2-result"), TEXT("Gate A2")},
    };
    if (CaptureStage >= UE_ARRAY_COUNT(Points)) return;
    const auto& Point = Points[CaptureStage];
    const bool bFinalAutonomyCapture = CaptureStage == UE_ARRAY_COUNT(Points) - 1;
    if (!Subsystem->GetScenarioName().Equals(Point.Scenario, ESearchCase::IgnoreCase)
        || Time < static_cast<double>(Point.Time)
        || (bFinalAutonomyCapture && !Subsystem->IsFinished())) return;
    Subsystem->SetCameraPreset(Point.Camera);
    ApplyCameraPreset(Point.Camera);
    if (const auto* CaptureSnapshot = Subsystem->GetSnapshot()) Reconcile(*CaptureSnapshot, 0.0f);

    const FString Directory = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("Screenshots"), TEXT("RampLab"));
    IFileManager::Get().MakeDirectory(*Directory, true);
    const FString Filename = FPaths::Combine(Directory, FString(Point.Name) + TEXT(".png"));
    FScreenshotRequest::RequestScreenshot(Filename, true, false, false, FIntRect(), true);
    UE_LOG(LogRampLab, Display, TEXT("RampLab capture saved: %s scenario=%s time=%.2f"),
        *Filename, *Subsystem->GetScenarioName(), Time);
    ++CaptureStage;
    if (CaptureStage == UE_ARRAY_COUNT(Points)) CaptureExitCountdown = 2.0f;
}

FVector ARampLabWorldActor::ToWorld(airside::Vec2 Meters, float HeightCm) const
{
    const auto* Subsystem = GetGameInstance()->GetSubsystem<URampLabSimulationSubsystem>();
    if (IsDemoAirport(Subsystem)) {
        static const float OperationalLayerHeightCm = static_cast<float>(
            FRampLabAirportPlacement::Load().OperationalLayerHeightCm);
        const FVector PresentationOffset = Subsystem == nullptr ? FVector::ZeroVector : Subsystem->GetPresentationOffsetCm();
        return FVector(Meters.x_m * 100.0, -Meters.y_m * 100.0,
            OperationalLayerHeightCm + HeightCm) + PresentationOffset;
    }
    return Placement.ToUnreal(Meters, HeightCm);
}

void ARampLabWorldActor::UpdateCamera(float DeltaSeconds)
{
    const auto* Subsystem = GetGameInstance() == nullptr ? nullptr : GetGameInstance()->GetSubsystem<URampLabSimulationSubsystem>();
    if (Subsystem != nullptr && AppliedCameraPreset != Subsystem->GetCameraPreset()) ApplyCameraPreset(Subsystem->GetCameraPreset());

    if (Subsystem != nullptr && (AppliedCameraPreset == TEXT("Follow Aircraft")
        || AppliedCameraPreset == TEXT("Demo Taxi Follow")
        || AppliedCameraPreset == TEXT("Demo Stand Follow")
        || AppliedCameraPreset == TEXT("Follow Vehicle") || (AppliedCameraPreset == TEXT("Demo Service Follow") || AppliedCameraPreset == TEXT("Demo Service Context"))
        || AppliedCameraPreset == TEXT("Demo Baggage Follow")
        || AppliedCameraPreset == TEXT("Cinematic")
        || AppliedCameraPreset == TEXT("CEO Hero")
        || AppliedCameraPreset == TEXT("Ramp Level"))) {
        const auto* Snapshot = Subsystem->GetSnapshot();
        if (Snapshot != nullptr && (AppliedCameraPreset == TEXT("Follow Aircraft")
            || AppliedCameraPreset == TEXT("Demo Taxi Follow")
            || AppliedCameraPreset == TEXT("Demo Stand Follow")
            || AppliedCameraPreset == TEXT("Cinematic") || AppliedCameraPreset == TEXT("CEO Hero")
            || AppliedCameraPreset == TEXT("Ramp Level"))) {
            auto Aircraft = std::ranges::find(Snapshot->aircraft, Subsystem->GetSelectedEntityId(),
                [](const auto& Item) { return Item.id.value(); });
            const bool bDemoTaxi = AppliedCameraPreset == TEXT("Demo Taxi Follow");
            const bool bDemoStand = AppliedCameraPreset == TEXT("Demo Stand Follow");
            const auto IsTaxiPresentationState = [](const auto& Item) {
                return Item.surface_state == "Pushback" || Item.surface_state == "Taxiing"
                    || Item.surface_state == "TaxiingToGate" || Item.surface_state == "WaitingForRunway"
                    || Item.surface_state == "RunwayOccupied";
            };
            if (bDemoTaxi) {
                // The cinematic fixture adds two arrivals. Prefer their live
                // inbound snapshots when they are taxiing, so the additional
                // activity remains visible without changing simulator authority.
                if (Subsystem->GetScenarioName().Equals(TEXT("internship_cinematic_showcase"), ESearchCase::IgnoreCase)) {
                    const auto Arrival = std::ranges::find_if(Snapshot->aircraft, [](const auto& Item) {
                        return (Item.flight_number == "DEMO202" || Item.flight_number == "DEMO303")
                            && (Item.surface_state == "TaxiingToGate" || Item.surface_state == "RunwayOccupied");
                    });
                    if (Arrival != Snapshot->aircraft.end()) Aircraft = Arrival;
                }
                if (Aircraft == Snapshot->aircraft.end() || !IsTaxiPresentationState(*Aircraft))
                    Aircraft = std::ranges::find_if(Snapshot->aircraft, IsTaxiPresentationState);
                // Keep the taxi chapter tracking a live aircraft through state
                // transitions that are not themselves taxi movement (for
                // example runway queueing or a short wait for shared traffic).
                if (Aircraft == Snapshot->aircraft.end())
                    Aircraft = std::ranges::find_if(Snapshot->aircraft, [](const auto& Item) {
                        return Item.state != airside::AircraftState::Scheduled
                            && Item.state != airside::AircraftState::Departed;
                    });
            } else if (Aircraft == Snapshot->aircraft.end() || Aircraft->state == airside::AircraftState::Scheduled
                || Aircraft->state == airside::AircraftState::Departed) {
                Aircraft = std::ranges::find_if(Snapshot->aircraft, [](const auto& Item) {
                    return Item.state != airside::AircraftState::Scheduled && Item.state != airside::AircraftState::Departed;
                });
            }
            if (Aircraft != Snapshot->aircraft.end()) {
                const auto Gate = std::ranges::find(Snapshot->gates, Aircraft->assigned_gate, &airside::GateSnapshot::id);
                const auto Position = Aircraft->surface_position_m.value_or(Gate == Snapshot->gates.end() ? airside::Vec2{} : Gate->position_m);
                const bool bCinematic = AppliedCameraPreset == TEXT("Cinematic")
                    || AppliedCameraPreset == TEXT("CEO Hero");
                const bool bRampLevel = AppliedCameraPreset == TEXT("Ramp Level");
                const float FocusHeightCm = bCinematic ? 520.0f : (bRampLevel ? 250.0f : bDemoTaxi ? 300.0f : bDemoStand ? 280.0f : 180.0f);
                const float FollowSpeed = bDemoTaxi ? 16.0f : bDemoStand ? 8.0f : bCinematic || bRampLevel ? 2.0f : 3.0f;
                const bool bCeoHero = AppliedCameraPreset == TEXT("CEO Hero");
                const float CameraFollowDeltaSeconds = DeltaSeconds * static_cast<float>(
                    FMath::Max(1.0, bDemoTaxi ? Subsystem->GetPlaybackSpeed()
                        : bCeoHero ? FMath::Sqrt(Subsystem->GetPlaybackSpeed()) : 1.0));
                FVector TargetFocus = ToWorld(Position, FocusHeightCm);
                if (bCeoHero) {
                    if (const AStaticMeshActor* RenderedAircraft = AircraftActors.FindRef(Aircraft->id.value()).Get()) {
                        if (const UStaticMeshComponent* Mesh = RenderedAircraft->GetStaticMeshComponent())
                            TargetFocus = Mesh->Bounds.Origin;
                    }
                }
                if (bDemoTaxi || bDemoStand) {
                    if (const AStaticMeshActor* RenderedAircraft = AircraftActors.FindRef(Aircraft->id.value()).Get()) {
                        if (const UStaticMeshComponent* Mesh = RenderedAircraft->GetStaticMeshComponent())
                            TargetFocus = Mesh->Bounds.Origin;
                    }
                    // Keep the synthetic airport in the taxi/departure frame:
                    // aim from the live aircraft toward the simulator-designated
                    // terminal apron. This changes only the presentation camera.
                    if (Snapshot->airport_design.has_value()) {
                        const auto TerminalArea = std::ranges::find_if(
                            Snapshot->airport_design->support_areas,
                            [](const auto& Area) {
                                return Area.kind == "terminal_apron" && !Area.footprint.empty();
                            });
                        if (TerminalArea != Snapshot->airport_design->support_areas.end()) {
                            double CenterX = 0.0;
                            double CenterY = 0.0;
                            for (const auto& Point : TerminalArea->footprint) {
                                CenterX += Point.x_m;
                                CenterY += Point.y_m;
                            }
                            const double PointCount = static_cast<double>(TerminalArea->footprint.size());
                            const FVector ContextTarget = ToWorld(
                                {CenterX / PointCount, CenterY / PointCount}, 120.0f);
                            const FVector ContextBearing = ContextTarget - TargetFocus;
                            if (!ContextBearing.IsNearlyZero()) {
                                const float ContextYaw = FMath::RadiansToDegrees(
                                    FMath::Atan2(ContextBearing.Y, ContextBearing.X));
                                CameraYaw = FMath::FixedTurn(CameraYaw, ContextYaw,
                                    55.0f * CameraFollowDeltaSeconds);
                            }
                        }
                    }
                }
                if (AppliedCameraPreset == TEXT("CEO Hero")) {
                    // Keep the showcase on a front three-quarter view. The fixed
                    // acceptance cameras retain their authored compositions.
                    const airside::Vec2 Ahead{
                        Position.x_m + std::cos(Aircraft->surface_heading_rad),
                        Position.y_m + std::sin(Aircraft->surface_heading_rad)};
                    const FVector Forward = (ToWorld(Ahead) - ToWorld(Position)).GetSafeNormal2D();
                    const FVector Right(-Forward.Y, Forward.X, 0.0f);
                    const FVector LookDirection = FRotator(0.0f, CameraYaw, 0.0f).Vector();
                    float Side = FVector::DotProduct(-LookDirection, Right) >= 0.0f ? 1.0f : -1.0f;
                    if (Snapshot->airport_design.has_value()) {
                        const auto Terminal = std::ranges::find_if(Snapshot->airport_design->support_areas,
                            [](const auto& Area) { return Area.kind == "terminal_apron" && !Area.footprint.empty(); });
                        if (Terminal != Snapshot->airport_design->support_areas.end()) {
                            double X = 0.0, Y = 0.0;
                            for (const auto& Point : Terminal->footprint) { X += Point.x_m; Y += Point.y_m; }
                            const double Count = static_cast<double>(Terminal->footprint.size());
                            const FVector Context = (ToWorld({X / Count, Y / Count}) - TargetFocus).GetSafeNormal2D();
                            const double ContextSide = FVector::DotProduct(Context, Right);
                            if (FMath::Abs(ContextSide) > 0.25)
                                Side = ContextSide > 0.0 ? -1.0f : 1.0f;
                        }
                    }
                    const FVector Look = -(Forward + Right * Side).GetSafeNormal2D();
                    const float DesiredYaw = FMath::RadiansToDegrees(FMath::Atan2(Look.Y, Look.X));
                    CameraYaw = FMath::FixedTurn(CameraYaw, DesiredYaw, 40.0f * DeltaSeconds);
                    CameraPitch = FMath::FInterpTo(CameraPitch, -12.0f, DeltaSeconds, 3.0f);
                }
                CameraFocus = FMath::VInterpTo(CameraFocus, TargetFocus, CameraFollowDeltaSeconds, FollowSpeed);
                if (bDemoTaxi && FParse::Param(FCommandLine::Get(), TEXT("RampLabTaxiCameraDiagnostics"))) {
                    static double LastTaxiCameraProbeSeconds = -1.0;
                    const double Now = GetWorld()->GetTimeSeconds();
                    if (Now - LastTaxiCameraProbeSeconds >= 1.0) {
                        const AStaticMeshActor* RenderedAircraft = AircraftActors.FindRef(Aircraft->id.value()).Get();
                        FVector2D ScreenPosition = FVector2D::ZeroVector;
                        const bool bProjected = RenderedAircraft != nullptr
                            && GetWorld()->GetFirstPlayerController() != nullptr
                            && GetWorld()->GetFirstPlayerController()->ProjectWorldLocationToScreen(
                                RenderedAircraft->GetStaticMeshComponent()->Bounds.Origin, ScreenPosition, true);
                        UE_LOG(LogRampLab, Display,
                            TEXT("GOAL53_SELECTED_TAXI_CAMERA sim_s=%lld flight=%s surface=%s position_m=(%.2f,%.2f) actor_cm=%s bounds_cm=%s camera_focus_cm=%s projected=%s screen=(%.1f,%.1f) yaw=%.1f pitch=%.1f"),
                            static_cast<long long>(Subsystem->GetPlaybackTime().count()),
                            UTF8_TO_TCHAR(Aircraft->flight_number.c_str()),
                            UTF8_TO_TCHAR(Aircraft->surface_state.c_str()), Position.x_m, Position.y_m,
                            RenderedAircraft == nullptr ? TEXT("none") : *RenderedAircraft->GetActorLocation().ToCompactString(),
                            RenderedAircraft == nullptr ? TEXT("none") : *RenderedAircraft->GetStaticMeshComponent()->Bounds.Origin.ToCompactString(),
                            *CameraFocus.ToCompactString(), bProjected ? TEXT("true") : TEXT("false"),
                            ScreenPosition.X, ScreenPosition.Y, CameraYaw, CameraPitch);
                        LastTaxiCameraProbeSeconds = Now;
                    }
                }
            }
        } else if (Snapshot != nullptr && (AppliedCameraPreset == TEXT("Follow Vehicle")
            || (AppliedCameraPreset == TEXT("Demo Service Follow") || AppliedCameraPreset == TEXT("Demo Service Context"))
            || AppliedCameraPreset == TEXT("Demo Baggage Follow"))) {
            auto Vehicle = Snapshot->vehicles.end();
            const airside::AircraftSnapshot* ServiceAircraft = nullptr;
            const bool bDemoAirportServiceView = Snapshot->airport_design.has_value()
                && Snapshot->airport_design->name == "RampLab Demo Airport";
            // Keep the fixed Goal 53 Follow Vehicle camera name, but frame its
            // synthetic-airport service phase with the same baggage-aware
            // aircraft/vehicle pairing used by the demo director. This avoids
            // following an unrelated fuel task or leaving the active baggage
            // vehicle and its aircraft separated by most of the frame.
            const bool bDemoServiceCamera = (AppliedCameraPreset == TEXT("Demo Service Follow") || AppliedCameraPreset == TEXT("Demo Service Context"))
                || (AppliedCameraPreset == TEXT("Follow Vehicle") && bDemoAirportServiceView);
            const bool bDemoBaggageCamera = AppliedCameraPreset == TEXT("Demo Baggage Follow");
            // An explicit viewer camera target must win over the default
            // baggage-service framing. This is presentation selection only:
            // the target ID comes from the simulator snapshot and does not
            // affect assignment, movement, or operational authority.
            if (FollowVehicleIdOverride != 0) {
                Vehicle = std::ranges::find(Snapshot->vehicles, FollowVehicleIdOverride,
                    [](const auto& Item) { return Item.id.value(); });
                if (Vehicle != Snapshot->vehicles.end()) {
                    for (const auto& Aircraft : Snapshot->aircraft) {
                        const auto* ActiveService = FindActiveAssignedService(*Snapshot, Aircraft.id);
                        if (ActiveService != nullptr && ActiveService->assigned_vehicle == Vehicle->id) {
                            ServiceAircraft = &Aircraft;
                            break;
                        }
                    }
                }
            }
            if (Vehicle == Snapshot->vehicles.end() && (bDemoServiceCamera || bDemoBaggageCamera)) {
                auto TrySelectBaggageAssignment = [&](const airside::AircraftSnapshot& Aircraft) {
                    if (Vehicle != Snapshot->vehicles.end()) return;
                    // A reassigned baggage task is the clearest view of
                    // recovery. Read the simulator's reassignment count and
                    // assigned vehicle without changing dispatch or movement.
                    const airside::ServiceTaskSnapshot* ActiveBaggage = nullptr;
                    const auto Turnaround = std::ranges::find(Snapshot->turnarounds, Aircraft.id,
                        &airside::TurnaroundSnapshot::aircraft);
                    if (Turnaround != Snapshot->turnarounds.end()) {
                        const auto Reassigned = std::ranges::find_if(Turnaround->tasks, [](const auto& Task) {
                            return Task.reassignments > 0 && Task.assigned_vehicle && !Task.completed_at
                                && (Task.type == airside::ServiceType::Baggage
                                    || Task.type == airside::ServiceType::BaggageLoad);
                        });
                        if (Reassigned != Turnaround->tasks.end()) ActiveBaggage = &*Reassigned;
                    }
                    if (ActiveBaggage == nullptr)
                        ActiveBaggage = FindAssignedService(
                            *Snapshot, Aircraft.id, airside::ServiceType::Baggage);
                    if (ActiveBaggage == nullptr)
                        ActiveBaggage = FindAssignedService(
                            *Snapshot, Aircraft.id, airside::ServiceType::BaggageLoad);
                    if (ActiveBaggage == nullptr) return;
                    Vehicle = std::ranges::find(Snapshot->vehicles, *ActiveBaggage->assigned_vehicle,
                        [](const auto& Item) { return Item.id; });
                    if (Vehicle != Snapshot->vehicles.end()) {
                        if (ActiveBaggage->reassignments > 0 && DemoBaggageVehicleId != Vehicle->id.value())
                            UE_LOG(LogRampLab, Display,
                                TEXT("GOAL53_RECOVERY_CAMERA flight=%s vehicle=%s reassignments=%llu presentation_only=true"),
                                UTF8_TO_TCHAR(Aircraft.flight_number.c_str()), UTF8_TO_TCHAR(Vehicle->name.c_str()),
                                static_cast<unsigned long long>(ActiveBaggage->reassignments));
                        DemoBaggageVehicleId = Vehicle->id.value();
                        DemoBaggageAircraftId = Aircraft.id.value();
                        ServiceAircraft = &Aircraft;
                    }
                };
                // Keep the presentation camera on the disruption/recovery
                // aircraft (AX101) through its baggage chapter rather than
                // jumping between every concurrently scheduled turnaround.
                if (Subsystem->GetScenarioName().Equals(TEXT("internship_showcase"), ESearchCase::IgnoreCase)
                    || Subsystem->GetScenarioName().Equals(TEXT("internship_live_demo"), ESearchCase::IgnoreCase)) {
                    const auto PrimaryAircraft = std::ranges::find(Snapshot->aircraft, std::string("AX101"),
                        &airside::AircraftSnapshot::flight_number);
                    if (PrimaryAircraft != Snapshot->aircraft.end()) TrySelectBaggageAssignment(*PrimaryAircraft);
                }
                for (const auto& Aircraft : Snapshot->aircraft) {
                    if (Vehicle != Snapshot->vehicles.end()) break;
                    TrySelectBaggageAssignment(Aircraft);
                }
                // Keep following the last snapshot-assigned baggage vehicle through
                // the short gaps between tasks; otherwise the general service
                // fallback jumps to a fueling vehicle mid-chapter.
                if (Vehicle == Snapshot->vehicles.end() && DemoBaggageVehicleId != 0) {
                    Vehicle = std::ranges::find(Snapshot->vehicles, DemoBaggageVehicleId,
                        [](const auto& Item) { return Item.id.value(); });
                    const auto Aircraft = std::ranges::find(Snapshot->aircraft, DemoBaggageAircraftId,
                        [](const auto& Item) { return Item.id.value(); });
                    if (Aircraft != Snapshot->aircraft.end()) ServiceAircraft = &*Aircraft;
                }
            }
            if (Vehicle == Snapshot->vehicles.end()) {
                for (const auto& Aircraft : Snapshot->aircraft) {
                    const auto* ActiveService = FindActiveAssignedService(*Snapshot, Aircraft.id);
                    if (ActiveService == nullptr) continue;
                    Vehicle = std::ranges::find(Snapshot->vehicles, *ActiveService->assigned_vehicle,
                        [](const auto& Item) { return Item.id; });
                    if (Vehicle != Snapshot->vehicles.end()) {
                        ServiceAircraft = &Aircraft;
                        break;
                    }
                }
            }
            if (Vehicle == Snapshot->vehicles.end())
                Vehicle = std::ranges::find(Snapshot->vehicles, Subsystem->GetSelectedEntityId(),
                    [](const auto& Item) { return Item.id.value(); });
            if (Vehicle == Snapshot->vehicles.end())
                Vehicle = std::ranges::find_if(Snapshot->vehicles, [](const auto& Item) {
                    return Item.assigned_aircraft.has_value() || Item.journey.has_value() || Item.observed_position_m.has_value();
                });
            if (Vehicle == Snapshot->vehicles.end() && !Snapshot->vehicles.empty()) Vehicle = Snapshot->vehicles.begin();
            if (Vehicle != Snapshot->vehicles.end()) {
                const float PlaybackScaledFollowSpeed = static_cast<float>(
                    FMath::Clamp(20.0 * Subsystem->GetPlaybackSpeed() / 10.0, 20.0, 200.0));
                FVector VehicleWorldPosition = FVector::ZeroVector;
                if (AStaticMeshActor* VehicleActor = VehicleActors.FindRef(Vehicle->id.value()).Get()) {
                    VehicleWorldPosition = VehicleActor->GetActorLocation();
                    CameraFocus = FMath::VInterpTo(CameraFocus,
                        VehicleActor->GetActorLocation() + FVector(0.0f, 0.0f, 85.0f), DeltaSeconds,
                        PlaybackScaledFollowSpeed);
                } else if (Vehicle->observed_position_m) {
                    VehicleWorldPosition = ToWorld(*Vehicle->observed_position_m, 160.0f);
                    CameraFocus = FMath::VInterpTo(CameraFocus,
                        ToWorld(*Vehicle->observed_position_m, 160.0f), DeltaSeconds,
                        PlaybackScaledFollowSpeed);
                }

                // Prefer the vehicle assigned to an active simulator service,
                // then view it from the service side of the aircraft.
                const bool bVehicleOnlyFocus = FParse::Param(
                    FCommandLine::Get(), TEXT("RampLabFollowVehicleFocusOnly"));
                if (bDemoBaggageCamera && ServiceAircraft != nullptr
                    && FParse::Param(FCommandLine::Get(), TEXT("RampLabBaggageDetailCamera"))) {
                    // Optional close shot of the snapshot-assigned tractor and its
                    // attached carts. The camera stays on the side away from the
                    // aircraft so the aircraft can remain in the background.
                    if (const AStaticMeshActor* Tractor = VehicleActors.FindRef(Vehicle->id.value()).Get()) {
                        const FVector Forward = Tractor->GetActorForwardVector().GetSafeNormal2D();
                        const FVector Right(-Forward.Y, Forward.X, 0.0f);
                        const auto Gate = std::ranges::find(Snapshot->gates, ServiceAircraft->assigned_gate,
                            &airside::GateSnapshot::id);
                        const auto Position = ServiceAircraft->surface_position_m.value_or(
                            Gate == Snapshot->gates.end() ? airside::Vec2{} : Gate->position_m);
                        const FVector AircraftPosition = ToWorld(Position, 300.0f);
                        const float Side = FVector::DotProduct(Right, VehicleWorldPosition - AircraftPosition) >= 0.0f
                            ? 1.0f : -1.0f;
                        const FVector ViewDirection = -Right * Side;
                        const float DesiredYaw = FMath::RadiansToDegrees(FMath::Atan2(ViewDirection.Y, ViewDirection.X));
                        const FVector Focus = VehicleWorldPosition - Forward * 450.0f + FVector(0.0f, 0.0f, 110.0f);
                        CameraFocus = FMath::VInterpTo(CameraFocus, Focus, DeltaSeconds, PlaybackScaledFollowSpeed);
                        CameraYaw = FMath::FixedTurn(CameraYaw, DesiredYaw, 90.0f * DeltaSeconds);
                        CameraPitch = FMath::FInterpTo(CameraPitch, -12.0f, DeltaSeconds, 5.0f);
                        CameraDistance = FMath::FInterpTo(CameraDistance, 2300.0f, DeltaSeconds, 5.0f);
                        CameraComponent->SetFieldOfView(45.0f);
                    }
                } else if (bDemoBaggageCamera) {
                    if (ServiceAircraft != nullptr) {
                        const auto Gate = std::ranges::find(Snapshot->gates, ServiceAircraft->assigned_gate,
                            &airside::GateSnapshot::id);
                        const auto AircraftPosition = ServiceAircraft->surface_position_m.value_or(
                            Gate == Snapshot->gates.end() ? airside::Vec2{} : Gate->position_m);
                        FVector AircraftWorldPosition = ToWorld(AircraftPosition, 430.0f);
                        if (const AStaticMeshActor* RenderedAircraft =
                            AircraftActors.FindRef(ServiceAircraft->id.value()).Get()) {
                            if (const UStaticMeshComponent* Mesh = RenderedAircraft->GetStaticMeshComponent())
                                AircraftWorldPosition = Mesh->Bounds.Origin;
                        }
                        const FVector VehicleFromAircraft = VehicleWorldPosition - AircraftWorldPosition;
                        const float PairDistance = VehicleFromAircraft.Size2D();
                        // Keep the baggage train centered until it is genuinely
                        // close to the aircraft. A wide pair midpoint during the
                        // long depot approach can point the camera at empty turf.
                        const bool bVehicleApproachingStand = PairDistance > 15000.0f;
                        const FVector PairFocus = bVehicleApproachingStand
                            ? VehicleWorldPosition + FVector(0.0f, 0.0f, 260.0f)
                            : (VehicleWorldPosition + AircraftWorldPosition) * 0.5f + FVector(0.0f, 0.0f, 300.0f);
                        CameraFocus = FMath::VInterpTo(CameraFocus, PairFocus, DeltaSeconds,
                            PlaybackScaledFollowSpeed);
                        // The v190 packaged frame preserved the full aircraft
                        // but left the assigned baggage train too small for a
                        // service chapter. Tighten the paired view by about
                        // twenty percent while retaining the broad-side angle
                        // and full aircraft context; this remains a camera-only
                        // presentation change.
                        const float DesiredDistance = bVehicleApproachingStand ? 3600.0f
                            : FMath::Clamp(6200.0f + PairDistance * 0.08f, 6600.0f, 8100.0f);
                        CameraDistance = FMath::FInterpTo(CameraDistance, DesiredDistance, DeltaSeconds, 7.0f);
                        if (!bVehicleApproachingStand && !VehicleFromAircraft.IsNearlyZero()) {
                            const FVector ViewForward = -VehicleFromAircraft.GetSafeNormal2D();
                            // Bias toward a broad side view of the aircraft and
                            // its assigned train. The previous nose-on angle
                            // let the wing hide the baggage equipment.
                            const float DesiredYaw = FMath::RadiansToDegrees(
                                FMath::Atan2(ViewForward.Y, ViewForward.X)) + 15.0f;
                            CameraYaw = FMath::FixedTurn(CameraYaw, DesiredYaw,
                                static_cast<float>(100.0 * Subsystem->GetPlaybackSpeed() / 10.0 * DeltaSeconds));
                        } else {
                            CameraYaw = 180.0f;
                        }
                        CameraPitch = bVehicleApproachingStand ? -10.0f : -16.0f;
                    } else {
                        CameraFocus = FMath::VInterpTo(CameraFocus,
                            VehicleWorldPosition + FVector(0.0f, 0.0f, 240.0f), DeltaSeconds,
                            PlaybackScaledFollowSpeed);
                        // Keep the simulator-driven baggage train large enough
                        // to read as equipment during its dedicated movement
                        // chapter; the aircraft/service chapter follows later.
                        CameraDistance = FMath::FInterpTo(CameraDistance, 2200.0f, DeltaSeconds, 8.0f);
                        CameraYaw = 0.0f;
                        CameraPitch = -7.0f;
                    }
                } else if (bVehicleOnlyFocus) {
                    // A supplemental equipment shot follows the selected
                    // simulator vehicle even when no service has started.
                    const AStaticMeshActor* VehicleActor = VehicleActors.FindRef(Vehicle->id.value()).Get();
                    if (VehicleActor != nullptr) {
                        const FVector Forward = VehicleActor->GetActorForwardVector().GetSafeNormal2D();
                        const FVector Side(-Forward.Y, Forward.X, 0.0f);
                        const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(Side.Y, Side.X));
                        CameraFocus = FMath::VInterpTo(CameraFocus, VehicleWorldPosition + FVector(0, 0, 110),
                            DeltaSeconds, PlaybackScaledFollowSpeed);
                        CameraYaw = FMath::FixedTurn(CameraYaw, Yaw, 180.0f * DeltaSeconds);
                        CameraPitch = FMath::FInterpTo(CameraPitch, -10.0f, DeltaSeconds, 5.0f);
                        const float Distance = FollowVehicleDistanceOverrideCm > 0.0f
                            ? FollowVehicleDistanceOverrideCm : 2200.0f;
                        CameraDistance = FMath::FInterpTo(CameraDistance, Distance, DeltaSeconds, 7.0f);
                    }
                } else if (bDemoServiceCamera) {
                    if (ServiceAircraft != nullptr) {
                        const auto Gate = std::ranges::find(Snapshot->gates, ServiceAircraft->assigned_gate,
                            &airside::GateSnapshot::id);
                        const auto AircraftPosition = ServiceAircraft->surface_position_m.value_or(
                            Gate == Snapshot->gates.end() ? airside::Vec2{} : Gate->position_m);
                        FVector AircraftWorldPosition = ToWorld(AircraftPosition, 430.0f);
                        if (const AStaticMeshActor* RenderedAircraft =
                            AircraftActors.FindRef(ServiceAircraft->id.value()).Get()) {
                            if (const UStaticMeshComponent* Mesh = RenderedAircraft->GetStaticMeshComponent())
                                AircraftWorldPosition = Mesh->Bounds.Origin;
                        }
                        const FVector VehicleFromAircraft = VehicleWorldPosition - AircraftWorldPosition;
                        const float PairDistance = VehicleFromAircraft.Size2D();
                        const bool bVehicleApproachingStand = PairDistance > 35000.0f;
                        const bool bCloseDemoService = (AppliedCameraPreset == TEXT("Demo Service Follow") || AppliedCameraPreset == TEXT("Demo Service Context"))
                            && PairDistance < 9000.0f && !VehicleFromAircraft.IsNearlyZero();
                        if (bCloseDemoService) {
                            // The demo-only close angle keeps the assigned service vehicle
                            // and aircraft in frame from the equipment side of the stand.
                            // Both positions come from the rendered simulator snapshot.
                            const FVector Focus = FMath::Lerp(VehicleWorldPosition, AircraftWorldPosition, 0.80f)
                                + FVector(0.0f, 0.0f, 120.0f);
                            CameraFocus = FMath::VInterpTo(CameraFocus, Focus, DeltaSeconds, PlaybackScaledFollowSpeed);
                            const float Heading = static_cast<float>(ServiceAircraft->surface_heading_rad);
                            const FVector AircraftForward(FMath::Cos(Heading), -FMath::Sin(Heading), 0.0f);
                            FVector ViewForward;
                            if (AppliedCameraPreset == TEXT("Demo Service Context")) {
                                // Frame the terminal from the live aircraft for an airport context shot.
                                ViewForward = FVector(-AircraftForward.X * 0.55f, -1.0f, 0.0f).GetSafeNormal2D();
                                if (Snapshot->airport_design.has_value()) {
                                    const auto Terminal = std::ranges::find_if(Snapshot->airport_design->support_areas,
                                        [](const auto& Area) { return Area.kind == "terminal_apron" && !Area.footprint.empty(); });
                                    if (Terminal != Snapshot->airport_design->support_areas.end()) {
                                        double X = 0.0, Y = 0.0;
                                        for (const auto& Point : Terminal->footprint) { X += Point.x_m; Y += Point.y_m; }
                                        const double Count = static_cast<double>(Terminal->footprint.size());
                                        const FVector Context = (ToWorld({X / Count, Y / Count}) - AircraftWorldPosition).GetSafeNormal2D();
                                        if (!Context.IsNearlyZero()) ViewForward = (Context - AircraftForward * 0.20f).GetSafeNormal2D();
                                    }
                                }
                            } else {
                                const FVector AircraftRight(-AircraftForward.Y, AircraftForward.X, 0.0f);
                                const float Side = FVector::DotProduct(AircraftRight, VehicleFromAircraft) >= 0.0f ? 1.0f : -1.0f;
                                ViewForward = (-AircraftRight * Side - AircraftForward * 0.50f).GetSafeNormal();
                            }
                            const float DesiredYaw = FMath::RadiansToDegrees(
                                FMath::Atan2(ViewForward.Y, ViewForward.X));
                            CameraYaw = FMath::FixedTurn(CameraYaw, DesiredYaw,
                                static_cast<float>(100.0 * Subsystem->GetPlaybackSpeed() / 10.0 * DeltaSeconds));
                            CameraPitch = FMath::FInterpTo(CameraPitch, -12.0f, DeltaSeconds, 5.0f);
                            CameraDistance = FMath::FInterpTo(CameraDistance,
                                FMath::Clamp(6200.0f + PairDistance * 0.12f, 6500.0f, 7800.0f), DeltaSeconds, 7.0f);
                        } else if (bVehicleApproachingStand) {
                            CameraFocus = FMath::VInterpTo(CameraFocus,
                                VehicleWorldPosition + FVector(0.0f, 0.0f, 260.0f), DeltaSeconds,
                                PlaybackScaledFollowSpeed);
                        } else {
                            // Bias the joint composition toward the aircraft:
                            // its full wing and tail span need room beside the
                            // much smaller service vehicle in the same frame.
                            const FVector PairFocus = FMath::Lerp(
                                VehicleWorldPosition, AircraftWorldPosition, 0.62f)
                                + FVector(0.0f, 0.0f, 300.0f);
                            CameraFocus = FMath::VInterpTo(CameraFocus, PairFocus, DeltaSeconds,
                                PlaybackScaledFollowSpeed);
                        }
                        if (!bCloseDemoService) {
                            const float DesiredDistance = bVehicleApproachingStand ? 6500.0f
                                : FollowVehicleDistanceOverrideCm > 0.0f
                                    ? FMath::Clamp(FollowVehicleDistanceOverrideCm, 6800.0f, 14000.0f)
                                    : FMath::Clamp(6600.0f + PairDistance * 0.05f, 6800.0f, 9000.0f);
                            CameraDistance = FMath::FInterpTo(CameraDistance, DesiredDistance, DeltaSeconds, 7.0f);
                            if (!VehicleFromAircraft.IsNearlyZero()) {
                                const FVector ViewForward = -VehicleFromAircraft.GetSafeNormal2D();
                                const float DesiredYaw = FMath::RadiansToDegrees(
                                    FMath::Atan2(ViewForward.Y, ViewForward.X)) + 90.0f;
                                CameraYaw = FMath::FixedTurn(CameraYaw, DesiredYaw,
                                    static_cast<float>(100.0 * Subsystem->GetPlaybackSpeed() / 10.0 * DeltaSeconds));
                            }
                            CameraPitch = bVehicleApproachingStand ? -11.0f : -7.0f;
                        }
                    } else {
                        auto Aircraft = std::ranges::find(Snapshot->aircraft,
                            Subsystem->GetSelectedEntityId(),
                            [](const auto& Item) { return Item.id.value(); });
                        if (Aircraft == Snapshot->aircraft.end() && !Snapshot->aircraft.empty())
                            Aircraft = Snapshot->aircraft.begin();
                        if (Aircraft != Snapshot->aircraft.end()) {
                            const auto Gate = std::ranges::find(Snapshot->gates, Aircraft->assigned_gate,
                                &airside::GateSnapshot::id);
                            const auto AircraftPosition = Aircraft->surface_position_m.value_or(
                                Gate == Snapshot->gates.end() ? airside::Vec2{} : Gate->position_m);
                            FVector AircraftWorldPosition = ToWorld(AircraftPosition, 430.0f);
                            if (const AStaticMeshActor* RenderedAircraft =
                                AircraftActors.FindRef(Aircraft->id.value()).Get()) {
                                if (const UStaticMeshComponent* Mesh = RenderedAircraft->GetStaticMeshComponent())
                                    AircraftWorldPosition = Mesh->Bounds.Origin;
                            }
                            CameraFocus = FMath::VInterpTo(CameraFocus,
                                AircraftWorldPosition + FVector(0.0f, 0.0f, 300.0f), DeltaSeconds,
                                PlaybackScaledFollowSpeed);
                        } else {
                            CameraFocus = FMath::VInterpTo(CameraFocus,
                                VehicleWorldPosition + FVector(0.0f, 0.0f, 240.0f), DeltaSeconds,
                                PlaybackScaledFollowSpeed);
                        }
                        CameraDistance = 9800.0f;
                        CameraYaw = -35.0f;
                        CameraPitch = -24.0f;
                    }
                } else if (ServiceAircraft != nullptr && !bVehicleOnlyFocus) {
                    const auto Gate = std::ranges::find(Snapshot->gates, ServiceAircraft->assigned_gate,
                        &airside::GateSnapshot::id);
                    const auto AircraftPosition = ServiceAircraft->surface_position_m.value_or(
                        Gate == Snapshot->gates.end() ? airside::Vec2{} : Gate->position_m);
                    const FVector AircraftWorldPosition = ToWorld(AircraftPosition, 430.0f);
                    CameraFocus = FMath::VInterpTo(CameraFocus,
                        (VehicleWorldPosition + AircraftWorldPosition) * 0.5f, DeltaSeconds, 5.0f);
                    const FVector VehicleFromAircraft = VehicleWorldPosition - ToWorld(AircraftPosition, 85.0f);
                    if (!VehicleFromAircraft.IsNearlyZero()) {
                        const FVector ViewForward = -VehicleFromAircraft.GetSafeNormal2D();
                        CameraYaw = FMath::RadiansToDegrees(FMath::Atan2(ViewForward.Y, ViewForward.X)) + 90.0f;
                    }
                }
                static double LastCameraDiagnosticSeconds = -100.0;
                if (FParse::Param(FCommandLine::Get(), TEXT("RampLabCameraDiagnostics"))) {
                    const double Now = GetWorld()->GetTimeSeconds();
                    if (Now - LastCameraDiagnosticSeconds >= 1.0) {
                        UE_LOG(LogRampLab, Display,
                            TEXT("Goal52 Follow Vehicle probe: vehicle_id=%d target_override=%s focus_only=%s active_service_aircraft=%s vehicle_world=%s focus=%s distance_cm=%.1f yaw=%.1f pitch=%.1f"),
                            Vehicle == Snapshot->vehicles.end() ? -1 : static_cast<int32>(Vehicle->id.value()),
                            FollowVehicleIdOverride == 0 ? TEXT("none") : *FString::FromInt(FollowVehicleIdOverride),
                            bVehicleOnlyFocus ? TEXT("true") : TEXT("false"),
                            ServiceAircraft == nullptr ? TEXT("none") : UTF8_TO_TCHAR(ServiceAircraft->flight_number.c_str()),
                            *VehicleWorldPosition.ToCompactString(), *CameraFocus.ToCompactString(),
                            CameraDistance, CameraYaw, CameraPitch);
                        LastCameraDiagnosticSeconds = Now;
                    }
                }
            }
        }
    }

    if (auto* Controller = GetWorld()->GetFirstPlayerController()) {
        const float Move = 18000.0f * DeltaSeconds;
        const FVector Forward = FRotationMatrix(FRotator(0.0f, CameraYaw, 0.0f)).GetUnitAxis(EAxis::X);
        const FVector Right = FRotationMatrix(FRotator(0.0f, CameraYaw, 0.0f)).GetUnitAxis(EAxis::Y);
        if (Controller->IsInputKeyDown(EKeys::W)) CameraFocus += Forward * Move;
        if (Controller->IsInputKeyDown(EKeys::S)) CameraFocus -= Forward * Move;
        if (Controller->IsInputKeyDown(EKeys::D)) CameraFocus += Right * Move;
        if (Controller->IsInputKeyDown(EKeys::A)) CameraFocus -= Right * Move;
        if (Controller->IsInputKeyDown(EKeys::Q)) CameraYaw -= 35.0f * DeltaSeconds;
        if (Controller->IsInputKeyDown(EKeys::E)) CameraYaw += 35.0f * DeltaSeconds;
        const float MinimumCameraDistance = AppliedCameraPreset == TEXT("Equipment Detail")
            ? 1000.0f : AppliedCameraPreset == TEXT("Belt Loader Detail")
                ? 800.0f : AppliedCameraPreset == TEXT("Demo Baggage Follow")
                    ? 1800.0f : (AppliedCameraPreset == TEXT("Demo Service Follow") || AppliedCameraPreset == TEXT("Demo Service Context"))
                        ? 3500.0f : FollowVehicleDistanceOverrideCm > 0.0f ? 1500.0f : 3500.0f;
        CameraDistance = FMath::Clamp(CameraDistance - Controller->GetInputAnalogKeyState(EKeys::MouseWheelAxis) * 5000.0f,
            MinimumCameraDistance, 260000.0f);
    }
    // A restrained presentation-only orbit adds parallax to the showcase.
    // Keep the underlying follow angles and all reference presets unchanged.
    float PresentationYaw = CameraYaw;
    float PresentationPitch = CameraPitch;
    if (Subsystem != nullptr && Subsystem->IsDemoMode()
        && (AppliedCameraPreset == TEXT("CEO Hero") || AppliedCameraPreset == TEXT("CEO Establishing")
            || AppliedCameraPreset == TEXT("CEO Apron Panorama"))) {
        const float CameraPhase = static_cast<float>(GetWorld()->GetTimeSeconds()) * 0.27f;
        PresentationYaw += 6.0f * FMath::Sin(CameraPhase);
        PresentationPitch += 1.2f * FMath::Sin(CameraPhase * 0.7f);
    }
    const FRotator Rotation(PresentationPitch, PresentationYaw, 0.0f);
    const FVector TargetLocation = CameraFocus - Rotation.Vector() * CameraDistance;
    if (bDemoCameraTransitionActive && Subsystem != nullptr && Subsystem->IsDemoMode()) {
        const float BlendDurationSeconds = AppliedCameraPreset == TEXT("Demo Taxi Follow")
            || (AppliedCameraPreset == TEXT("Demo Service Follow") || AppliedCameraPreset == TEXT("Demo Service Context")) ? 0.9f : 2.4f;
        DemoCameraTransitionElapsed = FMath::Min(BlendDurationSeconds,
            DemoCameraTransitionElapsed + DeltaSeconds);
        const float LinearAlpha = DemoCameraTransitionElapsed / BlendDurationSeconds;
        const float SmoothAlpha = LinearAlpha * LinearAlpha * (3.0f - 2.0f * LinearAlpha);
        CameraComponent->SetWorldLocation(FMath::Lerp(
            DemoCameraTransitionStartLocation, TargetLocation, SmoothAlpha));
        CameraComponent->SetWorldRotation(FQuat::Slerp(
            DemoCameraTransitionStartRotation.Quaternion(), Rotation.Quaternion(), SmoothAlpha).Rotator());
        if (LinearAlpha >= 1.0f) bDemoCameraTransitionActive = false;
    } else {
        bDemoCameraTransitionActive = false;
        CameraComponent->SetWorldRotation(Rotation);
        CameraComponent->SetWorldLocation(TargetLocation);
    }
}

void ARampLabWorldActor::ApplyCameraPreset(const FString& Preset)
{
    AppliedCameraPreset = Preset;
    const auto* Subsystem = GetGameInstance()->GetSubsystem<URampLabSimulationSubsystem>();
    const bool bDemoAirport = IsDemoAirport(Subsystem);
    if (bDemoAirport && (Preset == TEXT("Airport Overview") || Preset == TEXT("Overview") || Preset == TEXT("KAUO Overview"))) {
        CameraFocus = ToWorld({-180.0, 250.0}, 100.0f); CameraDistance = 72000.0f; CameraYaw = -28.0f; CameraPitch = -24.0f;
    } else if (bDemoAirport && Preset == TEXT("CEO Establishing")) {
        // A dedicated employer-demo composition frames the terminal frontage,
        // nearby hangars, and active apron at an oblique angle. Keep the
        // acceptance-suite Airport Overview camera untouched.
        CameraFocus = ToWorld({-30.0, 410.0}, 500.0f); CameraDistance = 20000.0f;
        CameraYaw = -55.0f; CameraPitch = -9.0f;
        CameraComponent->SetFieldOfView(48.0f);
    } else if (bDemoAirport && Preset == TEXT("CEO Apron Panorama")) {
        // Frame two adjacent stands with the terminal behind them. This
        // supplemental presentation view leaves the fixed suite unchanged.
        CameraFocus = ToWorld({-100.0, 310.0}, 320.0f); CameraDistance = 23000.0f;
        CameraYaw = -60.0f; CameraPitch = -16.0f;
        CameraComponent->SetFieldOfView(54.0f);
    } else if (bDemoAirport && Preset == TEXT("Portfolio Overview")) {
        // Establish the fictional airfield with terminal and stand activity at
        // a readable scale. This demo-only preset does not alter fixed Goal 53
        // reference cameras or operational geometry.
        CameraFocus = ToWorld({-220.0, 260.0}, 180.0f); CameraDistance = 34000.0f;
        CameraYaw = -36.0f; CameraPitch = -24.0f;
        CameraComponent->SetFieldOfView(46.0f);
    } else if (bDemoAirport && Preset == TEXT("Maintenance Court")) {
        // Supplemental view of the static, non-operational maintenance court.
        CameraFocus = ToWorld({-490.0, 370.0}, 350.0f);
        CameraDistance = 11500.0f; CameraYaw = -70.0f; CameraPitch = -18.0f;
        CameraComponent->SetFieldOfView(48.0f);
    } else if (bDemoAirport && Preset == TEXT("Equipment Court")) {
        // Frame the first remote holding court from the same authored stand
        // and apron bounds used by the environment. This is a static scenery
        // view and has no effect on simulator assignments or movement.
        const auto* Snapshot = Subsystem == nullptr ? nullptr : Subsystem->GetSnapshot();
        if (Snapshot != nullptr && Snapshot->airport_design.has_value()) {
            const auto& Design = *Snapshot->airport_design;
            const auto Apron = std::ranges::find_if(Design.regions,
                [](const auto& Region) { return Region.kind == "apron" && !Region.footprint.empty(); });
            TArray<double> StandX;
            for (const auto& Stand : Design.stands) {
                if (Stand.footprint.empty()) continue;
                double X = 0.0;
                for (const auto& Point : Stand.footprint) X += Point.x_m;
                StandX.Add(X / static_cast<double>(Stand.footprint.size()));
            }
            StandX.Sort();
            if (Apron != Design.regions.end() && StandX.Num() >= 2) {
                double MinY = Apron->footprint.front().y_m;
                for (const auto& Point : Apron->footprint) MinY = FMath::Min(MinY, Point.y_m);
                CameraFocus = ToWorld({(StandX[0] + StandX[1]) * 0.5, MinY + 25.0}, 120.0f);
            }
        }
        CameraDistance = 6000.0f; CameraYaw = -65.0f; CameraPitch = -20.0f;
        CameraComponent->SetFieldOfView(46.0f);
    } else if (bDemoAirport && Preset == TEXT("Equipment Yard")) {
        const auto* Snapshot = Subsystem == nullptr ? nullptr : Subsystem->GetSnapshot();
        if (Snapshot != nullptr && Snapshot->airport_design.has_value()) {
            const auto Area = std::ranges::find_if(Snapshot->airport_design->support_areas,
                [](const auto& Support) { return Support.kind == "gse_depot" && !Support.footprint.empty(); });
            if (Area != Snapshot->airport_design->support_areas.end()) {
                double MinX = Area->footprint.front().x_m, MaxX = MinX;
                double MinY = Area->footprint.front().y_m, MaxY = MinY;
                for (const auto& Point : Area->footprint) {
                    MinX = FMath::Min(MinX, Point.x_m); MaxX = FMath::Max(MaxX, Point.x_m);
                    MinY = FMath::Min(MinY, Point.y_m); MaxY = FMath::Max(MaxY, Point.y_m);
                }
                CameraFocus = ToWorld({(MinX + MaxX) * 0.5, MinY + 8.0}, 120.0f);
            }
        }
        CameraDistance = 4000.0f; CameraYaw = -35.0f; CameraPitch = -20.0f;
    } else if (bDemoAirport && Preset == TEXT("Equipment Detail")) {
        const auto* Snapshot = Subsystem == nullptr ? nullptr : Subsystem->GetSnapshot();
        if (Snapshot != nullptr && Snapshot->airport_design.has_value()) {
            const auto Area = std::ranges::find_if(Snapshot->airport_design->support_areas,
                [](const auto& Support) { return Support.kind == "gse_depot" && !Support.footprint.empty(); });
            if (Area != Snapshot->airport_design->support_areas.end()) {
                double MinX = Area->footprint.front().x_m, MinY = Area->footprint.front().y_m;
                for (const auto& Point : Area->footprint) {
                    MinX = FMath::Min(MinX, Point.x_m);
                    MinY = FMath::Min(MinY, Point.y_m);
                }
                // Put this supplementary presentation camera inside the
                // simulator-defined depot, on the open side of the first
                // statically staged train. The prior outside-fence angle let
                // the perimeter mesh cross the tractor and trailer silhouettes.
                // No reference camera or simulator entity is changed.
                const double TrainCenterX = MinX + 10.0;
                const double TrainCenterY = MinY + 15.0;
                CameraFocus = ToWorld({TrainCenterX, TrainCenterY}, 145.0f);
            }
        }
        CameraDistance = 1450.0f; CameraYaw = 141.0f; CameraPitch = -25.0f;
        CameraComponent->SetFieldOfView(40.0f);
    } else if (bDemoAirport && Preset == TEXT("Baggage Train Detail")) {
        const auto* Snapshot = Subsystem == nullptr ? nullptr : Subsystem->GetSnapshot();
        if (Snapshot != nullptr && Snapshot->airport_design.has_value()) {
            const auto Area = std::ranges::find_if(Snapshot->airport_design->support_areas,
                [](const auto& Support) { return Support.kind == "gse_depot" && !Support.footprint.empty(); });
            if (Area != Snapshot->airport_design->support_areas.end()) {
                double MinX = Area->footprint.front().x_m, MinY = Area->footprint.front().y_m;
                for (const auto& Point : Area->footprint) {
                    MinX = FMath::Min(MinX, Point.x_m);
                    MinY = FMath::Min(MinY, Point.y_m);
                }
                // Frame the existing static baggage train from its long side,
                // keeping the tractor and all three coupled carts in view.
                // This is a supplemental camera and does not create or move
                // an operational simulator entity.
                CameraFocus = ToWorld({MinX + 8.0, MinY + 14.0}, 140.0f);
            }
        }
        CameraDistance = 1900.0f; CameraYaw = 180.0f; CameraPitch = -10.0f;
        CameraComponent->SetFieldOfView(40.0f);
    } else if (bDemoAirport && Preset == TEXT("Belt Loader Detail")) {
        const auto* Snapshot = Subsystem == nullptr ? nullptr : Subsystem->GetSnapshot();
        if (Snapshot != nullptr && Snapshot->airport_design.has_value()) {
            const auto Area = std::ranges::find_if(Snapshot->airport_design->support_areas,
                [](const auto& Support) { return Support.kind == "gse_depot" && !Support.footprint.empty(); });
            if (Area != Snapshot->airport_design->support_areas.end()) {
                double MinX = Area->footprint.front().x_m, MaxX = MinX, MinY = Area->footprint.front().y_m;
                for (const auto& Point : Area->footprint) {
                    MinX = FMath::Min(MinX, Point.x_m);
                    MaxX = FMath::Max(MaxX, Point.x_m);
                    MinY = FMath::Min(MinY, Point.y_m);
                }
                // This supplementary view inspects the original project-owned
                // static belt loader staged in the simulator-authored depot.
                // It changes only presentation framing, not simulator state.
                CameraFocus = ToWorld({(MinX + MaxX) * 0.5 - 29.0, MinY + 14.0}, 145.0f);
            }
        }
        CameraDistance = 2300.0f; CameraYaw = 0.0f; CameraPitch = -13.0f;
        CameraComponent->SetFieldOfView(40.0f);
    } else if (bDemoAirport && Preset == TEXT("Hangar")) {
        CameraFocus = ToWorld({600.0, 520.0}, 350.0f);
        const auto* Snapshot = Subsystem == nullptr ? nullptr : Subsystem->GetSnapshot();
        if (Snapshot != nullptr && Snapshot->airport_design.has_value()) {
            const auto Area = std::ranges::find_if(Snapshot->airport_design->support_areas,
                [](const auto& Support) { return Support.kind == "maintenance_overflow" && !Support.footprint.empty(); });
            if (Area != Snapshot->airport_design->support_areas.end()) {
                double MinX = Area->footprint.front().x_m, MaxX = MinX;
                double MinY = Area->footprint.front().y_m, MaxY = MinY;
                for (const auto& Point : Area->footprint) {
                    MinX = FMath::Min(MinX, Point.x_m);
                    MaxX = FMath::Max(MaxX, Point.x_m);
                    MinY = FMath::Min(MinY, Point.y_m);
                    MaxY = FMath::Max(MaxY, Point.y_m);
                }
                CameraFocus = ToWorld({(MinX + MaxX) * 0.5, (MinY + MaxY) * 0.5}, 350.0f);
            }
        }
        CameraDistance = 12500.0f; CameraYaw = -38.0f; CameraPitch = -18.0f;
    } else if (bDemoAirport && Preset == TEXT("Landside")) {
        const auto* Snapshot = Subsystem == nullptr ? nullptr : Subsystem->GetSnapshot();
        if (Snapshot != nullptr && Snapshot->airport_design.has_value()) {
            const auto TerminalArea = std::ranges::find_if(Snapshot->airport_design->support_areas,
                [](const auto& Area) { return Area.kind == "terminal_apron" && !Area.footprint.empty(); });
            if (TerminalArea != Snapshot->airport_design->support_areas.end()) {
                double MinX = TerminalArea->footprint.front().x_m, MaxX = MinX, MaxY = TerminalArea->footprint.front().y_m;
                for (const auto& Point : TerminalArea->footprint) {
                    MinX = FMath::Min(MinX, Point.x_m);
                    MaxX = FMath::Max(MaxX, Point.x_m);
                    MaxY = FMath::Max(MaxY, Point.y_m);
                }
                CameraFocus = ToWorld({(MinX + MaxX) * 0.5, MaxY + 34.0}, 120.0f);
            }
        }
        CameraDistance = 46000.0f; CameraYaw = 58.0f; CameraPitch = -22.0f;
        CameraComponent->SetFieldOfView(58.0f);
    } else if (bDemoAirport && Preset == TEXT("Apron")) {
        CameraFocus = ToWorld({-410.0, 275.0}, 130.0f); CameraDistance = 10500.0f; CameraYaw = -42.0f; CameraPitch = -19.0f;
    } else if (bDemoAirport && (Preset == TEXT("Ramp") || Preset == TEXT("Ramp Level"))) {
        CameraFocus = ToWorld({-410.0, 275.0}, 250.0f); CameraDistance = 5200.0f; CameraYaw = -30.0f; CameraPitch = -6.0f;
    } else if (bDemoAirport && Preset == TEXT("Operations")) {
        CameraFocus = ToWorld({0.0, 80.0}, 120.0f); CameraDistance = 87000.0f; CameraYaw = -25.0f; CameraPitch = -37.0f;
    } else if (bDemoAirport && Preset == TEXT("Hold Short")) {
        const auto* Snapshot = Subsystem == nullptr ? nullptr : Subsystem->GetSnapshot();
        if (Snapshot != nullptr && Snapshot->airport_design.has_value()
            && !Snapshot->airport_design->runways.empty()) {
            const auto& Runway = Snapshot->airport_design->runways.front();
            CameraFocus = ToWorld(Runway.threshold_09, 120.0f);
            const auto HoldNode = std::ranges::find(Snapshot->road_nodes, Runway.departure_hold_node,
                &airside::RoadNodeSnapshot::id);
            if (HoldNode != Snapshot->road_nodes.end()) CameraFocus = ToWorld(HoldNode->position_m, 120.0f);
        } else {
            CameraFocus = ToWorld({0.0, 0.0}, 120.0f);
        }
        CameraDistance = 2500.0f; CameraYaw = 0.0f; CameraPitch = -10.0f;
    } else if (bDemoAirport && Preset == TEXT("Cinematic")) {
        CameraFocus = ToWorld({-410.0, 275.0}, 520.0f); CameraDistance = 5600.0f; CameraYaw = -30.0f; CameraPitch = -10.0f;
    } else if (bDemoAirport && Preset == TEXT("CEO Hero")) {
        // Wider snapshot-follow composition for the internship showcase. The
        // original Cinematic camera remains unchanged for the fixed suite.
        CameraFocus = ToWorld({-410.0, 275.0}, 520.0f); CameraDistance = 6500.0f;
        CameraYaw = -30.0f; CameraPitch = -10.0f;
    } else if (bDemoAirport && Preset == TEXT("Demo Cargo Court")) {
        // Inspect the visual-only freight apron and cargo hall together.
        CameraFocus = ToWorld({165.0, 507.0}, 350.0f);
        CameraDistance = 10500.0f; CameraYaw = -75.0f; CameraPitch = -22.0f;
    } else if (bDemoAirport && Preset == TEXT("Demo Runway Touchdown")) {
        // Inspect the synthetic touchdown zone at runway scale. This optional
        // composition leaves the fixed Runway acceptance camera unchanged.
        CameraFocus = ToWorld({-500.0, 0.0}, 80.0f); CameraDistance = 18000.0f;
        CameraYaw = 150.0f; CameraPitch = -16.0f;
    } else if (bDemoAirport && Preset == TEXT("Runway")) {
        CameraFocus = ToWorld({0.0, 15.0}, 0.0f); CameraDistance = 82000.0f; CameraYaw = -90.0f; CameraPitch = -40.0f;
    } else if (bDemoAirport && Preset == TEXT("Gate A2")) {
        CameraFocus = ToWorld({-200.0, 270.0}, 0.0f); CameraDistance = 26000.0f; CameraYaw = -30.0f; CameraPitch = -42.0f;
    } else if (bDemoAirport && Preset == TEXT("Gate A4")) {
        CameraFocus = ToWorld({200.0, 270.0}, 0.0f); CameraDistance = 26000.0f; CameraYaw = -30.0f; CameraPitch = -42.0f;
    } else if (bDemoAirport && Preset == TEXT("Gate A1")) {
        CameraFocus = ToWorld({-410.0, 275.0}, 170.0f); CameraDistance = 19000.0f; CameraYaw = -30.0f; CameraPitch = -34.0f;
    } else if (bDemoAirport && Preset == TEXT("Demo Taxi Follow")) {
        // Keep the moving aircraft readable while retaining the terminal apron
        // as context. The earlier 220 m wide-lens shot made the aircraft look
        // stranded in empty turf; this remains presentation-only and follows
        // the simulator-authored aircraft transform.
        CameraFocus = ToWorld({200.0, 100.0}, 300.0f); CameraDistance = 12500.0f;
        CameraYaw = -164.0f; CameraPitch = -8.0f;
        CameraComponent->SetFieldOfView(45.0f);
    } else if (bDemoAirport && Preset == TEXT("Demo Stand Follow")) {
        // Hold a closer aircraft composition after taxi-in completes and before
        // the simulator assigns baggage service. This is presentation-only.
        CameraFocus = ToWorld({-410.0, 275.0}, 280.0f); CameraDistance = 10000.0f;
        CameraYaw = -35.0f; CameraPitch = -34.0f;
        CameraComponent->SetFieldOfView(55.0f);
    } else if (bDemoAirport && Preset == TEXT("Follow Aircraft")) {
        CameraFocus = ToWorld({200.0, 270.0}, 430.0f); CameraDistance = 11000.0f; CameraYaw = 20.0f; CameraPitch = -25.0f;
    } else if (bDemoAirport && Preset == TEXT("Follow Vehicle")) {
        CameraFocus = ToWorld({0.0, 430.0}, 160.0f); CameraDistance = 10500.0f; CameraYaw = 325.0f; CameraPitch = -12.0f;
    } else if (bDemoAirport && (Preset == TEXT("Demo Service Follow") || Preset == TEXT("Demo Service Context"))) {
        // Tighter presentation-only framing keeps an actively assigned service vehicle
        // and its aircraft in view together; position and service selection still come
        // exclusively from the authoritative simulator snapshot.
        CameraFocus = ToWorld({0.0, 430.0}, 220.0f);
        CameraDistance = 4800.0f; CameraYaw = 325.0f; CameraPitch = -18.0f;
        CameraComponent->SetFieldOfView(52.0f);
    } else if (bDemoAirport && Preset == TEXT("Demo Baggage Follow")) {
        // The director resolves the assigned vehicle and follows its snapshot
        // pose for a short moving-equipment shot during the service chapter.
        CameraFocus = ToWorld({0.0, 430.0}, 180.0f);
        CameraDistance = 4200.0f; CameraYaw = 90.0f; CameraPitch = -8.0f;
        CameraComponent->SetFieldOfView(60.0f);
    } else if (Preset == TEXT("Overview") || Preset == TEXT("KAUO Overview") || Preset == TEXT("KAUOOverview")) {
        CameraFocus = ToWorld({0.0, 10.0}); CameraDistance = 220000.0f; CameraYaw = -42.0f; CameraPitch = -68.0f;
    } else if (Preset == TEXT("Runway") || Preset == TEXT("KAUORunways")) {
        CameraFocus = ToWorld({0.0, 0.0}); CameraDistance = 105000.0f; CameraYaw = 0.0f; CameraPitch = -88.0f;
    } else if (Preset == TEXT("Apron") || Preset == TEXT("KAUOApron")) {
        CameraFocus = ToWorld({115.0, -138.0}); CameraDistance = 29000.0f; CameraYaw = -38.0f; CameraPitch = -52.0f;
    } else if (Preset == TEXT("KAUOIntersection")) {
        CameraFocus = ToWorld({-193.0, 458.0}); CameraDistance = 48000.0f; CameraYaw = 0.0f; CameraPitch = -86.0f;
    } else if (Preset == TEXT("Ramp")) {
        CameraFocus = ToWorld({120.0, 0.0}); CameraDistance = 40000.0f; CameraYaw = -42.0f; CameraPitch = -55.0f;
    } else if (Preset == TEXT("Gate A2")) {
        CameraFocus = ToWorld({240.0, 0.0}); CameraDistance = 18500.0f; CameraYaw = -60.0f; CameraPitch = -43.0f;
    } else if (Preset == TEXT("Service Roads")) {
        CameraFocus = ToWorld({120.0, 0.0}); CameraDistance = 36000.0f; CameraYaw = -18.0f; CameraPitch = -62.0f;
    } else if (Preset == TEXT("Follow Aircraft")) {
        CameraFocus = ToWorld({115.0, -138.0}, 180.0f); CameraDistance = 15000.0f; CameraYaw = -50.0f; CameraPitch = -30.0f;
    } else if (Preset == TEXT("Follow Vehicle")) {
        CameraFocus = ToWorld({115.0, -138.0}, 160.0f); CameraDistance = 9000.0f; CameraYaw = -35.0f; CameraPitch = -25.0f;
    } else {
        CameraFocus = FVector(15000.0f, 0.0f, 0.0f); CameraDistance = 82000.0f; CameraYaw = -38.0f; CameraPitch = -54.0f;
    }
    // Fixed airport compositions target the static presentation design. ToWorld
    // also offsets simulator entities when the operational scenario uses a local
    // graph, so remove that offset from these fixed camera anchors. Follow views
    // retain the offset and track the actual simulator snapshot positions.
    if (Subsystem != nullptr && Preset != TEXT("Follow Aircraft")
        && Preset != TEXT("Demo Taxi Follow") && Preset != TEXT("Demo Stand Follow") && Preset != TEXT("Follow Vehicle")
        && Preset != TEXT("Demo Service Follow") && Preset != TEXT("Demo Service Context") && Preset != TEXT("Demo Baggage Follow"))
        CameraFocus -= Subsystem->GetPresentationOffsetCm();
    if (Preset != TEXT("Equipment Detail") && Preset != TEXT("Belt Loader Detail")
        && Preset != TEXT("Portfolio Overview")
        && Preset != TEXT("Demo Taxi Follow")
        && Preset != TEXT("Demo Stand Follow")
        && Preset != TEXT("Demo Service Follow") && Preset != TEXT("Demo Service Context")
        && Preset != TEXT("Demo Baggage Follow"))
        CameraComponent->SetFieldOfView(48.0f);
    if (Preset == TEXT("Follow Vehicle") && FollowVehicleDistanceOverrideCm > 0.0f)
        CameraDistance = FollowVehicleDistanceOverrideCm;
    UE_LOG(LogRampLab, Display,
        TEXT("Camera preset applied: name='%s' focus=%s distance_cm=%.1f yaw=%.1f pitch=%.1f"),
        *Preset, *CameraFocus.ToCompactString(), CameraDistance, CameraYaw, CameraPitch);
}
