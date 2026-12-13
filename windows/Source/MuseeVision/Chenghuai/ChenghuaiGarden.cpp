#include "Chenghuai/ChenghuaiGeometry.h"

#include "Chenghuai/ChenghuaiGardenPlan.h"
#include "Chenghuai/ChenghuaiFloor.h"
#include "Chenghuai/ChenghuaiHall.h"
#include "Chenghuai/ChenghuaiParts.h"
#include "Chenghuai/ChenghuaiPlan.h"
#include "Chenghuai/ChenghuaiRockery.h"
#include "Chenghuai/ChenghuaiWater.h"

/**
 * The garden (Garden board, 臥遊): white walls under grey tile copings, the covered walk along the house's wall, the pond
 * with its rock-lined banks, the zigzag bridge, the flower hall (花厅 · 林泉) and its terrace, the water pavilion (水榭 ·
 * 知魚), the rockery (假山) and its hexagonal pavilion (亭 · 見山), the paths of pebble mosaic. Chestnut timber.
 */
namespace ChenghuaiGardenBuild
{
	namespace Kit = ChenghuaiKit;
	namespace CB = ChenghuaiBuild;
	namespace CH = Chenghuai;
	namespace GP = ChenghuaiGardenPlan;
	namespace CP = ChenghuaiParts;
	using namespace ChenghuaiHall;
	using Kit::FLocal;
	using Kit::FProfile;
	using CB::FChMeshes;

	constexpr double Ground = 0.02;          // the garden's earth, a little over the grounds' plane (a centimetre under the
	                                         // buildings' footing courses, which stood coplanar with it and flickered)
	constexpr double PondBed = -0.85;        // the pond's bed where it is deep
	constexpr double PondShallow = -0.46;    // over the Classical Hall's tribune

	FLocal Frame(double X, double Y, double UX, double UY, double VX, double VY)
	{
		FLocal L;
		L.Origin = FVector2D(X, Y);
		L.U = FVector2D(UX, UY);
		L.V = FVector2D(VX, VY);
		return L;
	}

	/** The bed's depth at a point: shallow over the tribune's masonry (r 7.9 about (0, −39.3), top −0.55). */
	double BedAt(const FVector2D& P)
	{
		const double R = FVector2D::Distance(P, FVector2D(CH::TribuneCX, CH::TribuneCY));
		const double T = FMath::Clamp((R - (CH::TribuneShell + 0.4)) / 1.5, 0.0, 1.0);
		return FMath::Lerp(PondShallow, PondBed, T);
	}

	TArray<FVector2D> Poly(const double (*Pts)[2], int32 N)
	{
		TArray<FVector2D> Out;
		for (int32 i = 0; i < N; ++i) { Out.Add(FVector2D(Pts[i][0], Pts[i][1])); }
		return Out;
	}

	// ------------------------------------------------------------------------------------------------ walls

	void Walls(FChMeshes& Out)
	{
		CP::FWallSpec W;
		W.BasePart = CB::BrickFine;
		W.BodyPart = CB::PlasterWhite;
		W.BaseH = 0.55;
		W.Height = 3.6;
		// North (y −61.9 … −61.4), east (x 16.4 … 16.9), south (y −17.5 … −17.0).
		// Leak windows (漏窗) of grey tile and brick in the white walls, where the garden's paths and the rockery look at
		// them (Garden board: ice-crack, coins, hexagons, crabapple, octagon), none behind the pavilion or the flower hall.
		using CP::EHole;
		CP::Wall(Out, Frame(0.0, CH::SiteN, 1, 0, 0, 1), CH::HouseE, CH::SiteE, 0.0, CH::Wall, W,
				 {{EHole::Window, 3.9, 4.9, 1.15, 2.15, 2}, {EHole::Window, 15.0, 16.0, 1.15, 2.15, 4}});
		CP::Wall(Out, Frame(CH::GardenInE, 0.0, 0, -1, 1, 0), -CH::InS, -CH::InN, 0.0, CH::Wall, W,
				 {{EHole::Window, 38.0, 39.0, 1.15, 2.15, 0}, {EHole::Window, 42.6, 43.6, 1.15, 2.15, 1}, {EHole::Window, 54.8, 55.8, 1.15, 2.15, 2}});
		CP::Wall(Out, Frame(0.0, CH::InS, 1, 0, 0, 1), CH::HouseE, CH::GardenInE, 0.0, CH::Wall, W,
				 {{EHole::Window, 4.4, 5.4, 1.15, 2.15, 4}, {EHole::Window, 14.2, 15.2, 1.15, 2.15, 0}});
	}

	// ------------------------------------------------------------------------------------------------ the ground and the pond

	void GroundAndPond(FChMeshes& Out)
	{
		const TArray<FVector2D> Edge = ChenghuaiWater::PondOutline();
		const TArray<FVector2D> Site = {FVector2D(CH::HouseE, CH::InN), FVector2D(CH::GardenInE, CH::InN), FVector2D(CH::GardenInE, CH::InS), FVector2D(CH::HouseE, CH::InS)};
		// The earth: a sheet at Ground with the pond cut out (the rockery and paths stand on it).
		Out[CB::GardenGround].Begin(TEXT("Garden ground"), false);
		Kit::Planar(Out[CB::GardenGround].M, Site, {Edge}, FVector(0, 0, Ground), FVector(1, 0, 0), FVector(0, 1, 0), FVector(0, 0, 1),
					&Kit::PlanUV);
		// The bank: from the edge down under the water, stepping in to the bed; then the bed.
		const int32 N = Edge.Num();
		FVector2D C = FVector2D::ZeroVector;
		for (const FVector2D& P : Edge) { C += P; }
		C /= N;
		const double Sign = Kit::Area2(Edge) > 0.0 ? 1.0 : -1.0;
		auto Inward = [&](int32 i)
		{
			const FVector2D T = (Edge[(i + 1) % N] - Edge[(i + N - 1) % N]).GetSafeNormal();
			return FVector2D(-T.Y, T.X) * Sign;   // left of a counter-clockwise walk: inwards
		};
		TArray<FVector> Lip, Toe;
		TArray<FVector2D> Bed;
		for (int32 i = 0; i < N; ++i)
		{
			const FVector2D In = Inward(i);
			const FVector2D P = Edge[i], Q = Edge[i] + In * 0.45;
			Lip.Add(FVector(P.X, P.Y, Ground));
			Toe.Add(FVector(Q.X, Q.Y, BedAt(Q)));
			Bed.Add(Q);
		}
		Lip.Add(FVector(Lip[0]));
		Toe.Add(FVector(Toe[0]));
		Out[CB::PondBed].Begin(TEXT("Pond bank"), false);
		for (int32 i = 0; i < N; ++i)
		{
			const FVector A = Lip[i], B = Lip[i + 1], Cc = Toe[i + 1], D = Toe[i];
			const FVector Nrm = FVector::CrossProduct(B - A, D - A).GetSafeNormal();
			const FVector Up = FVector(C.X - A.X, C.Y - A.Y, 0.0).GetSafeNormal() + FVector(0, 0, 0.3);
			Out[CB::PondBed].M.Rect(A, B, Cc, D, FVector::DotProduct(Nrm, Up) >= 0.0 ? Nrm : -Nrm);
		}
		// The bed: a fan from the middle, each point at its own depth.
		Out[CB::PondBed].Begin(TEXT("Pond bed"), false);
		{
			Kit::FMeshData& M = Out[CB::PondBed].M;
			const TArray<int32> Tris = Kit::EarClip(Bed);
			const int32 Base = M.Positions.Num();
			for (const FVector2D& P : Bed) { M.Vertex(FVector(P.X, P.Y, BedAt(P)), FVector(0, 0, 1), P); }
			for (int32 t = 0; t + 2 < Tris.Num(); t += 3) { M.Tri(Base + Tris[t], Base + Tris[t + 1], Base + Tris[t + 2]); }
		}
		// Rocks along the edge (湖石驳岸): irregular blocks sitting on the bank, reaching a little over the water.
		ChenghuaiRockery::EdgeRocks(Out[CB::BankStone], Edge, Ground, CH::WaterLevel);
		// The visitor's guard: a low fence 0.25 m in over the water all round (not drawn), open where the zigzag bridge
		// leaves the bank (a guard across its ends kept the visitor off it).
		auto NearBridge = [](const FVector2D& P)
		{
			for (int32 b = 0; b + 1 < UE_ARRAY_COUNT(CH::Bridge); ++b)
			{
				const FVector2D BA(CH::Bridge[b][0], CH::Bridge[b][1]), BB(CH::Bridge[b + 1][0], CH::Bridge[b + 1][1]);
				const FVector2D D = (BB - BA).GetSafeNormal();
				const FVector2D QA = BA - D * 0.6, QB = BB + D * 0.6;   // the slabs run on half a width past each turn
				const double T = FMath::Clamp(FVector2D::DotProduct(P - QA, QB - QA) / FMath::Max(1e-6, (QB - QA).SizeSquared()), 0.0, 1.0);
				if (FVector2D::Distance(P, QA + (QB - QA) * T) < 0.8) { return true; }
			}
			return false;
		};
		auto GuardPoint = [&](int32 I)
		{
			FVector2D P = Edge[I] + Inward(I) * 0.25;
			// Water continues beneath the pavilion. Its visitor limit follows
			// the deck nose instead of the submerged bank. A 300 mm capsule
			// meets the 50 mm rail with its centre 50 mm inside the deck.
			if (Edge[I].Y >= CH::WaterPavY0 - 0.1 && Edge[I].Y <= CH::WaterPavY1 + 0.1 && Edge[I].X > CH::WaterPavX0 - 0.5)
			{
				P.X = CH::WaterPavX0 - 0.275;
			}
			// Let the visitor stand on the last tread. A 300 mm capsule stops
			// 50 mm before the nose against the inside face of the 50 mm rail.
			if (P.Y < CH::WaterStairY + 0.275 && FMath::Abs(P.X - CH::WaterStairX) < CH::WaterStairHalf + 0.25)
			{
				P.Y = CH::WaterStairY + 0.275;
			}
			return P;
		};
		for (int32 i = 0; i < N; ++i)
		{
			const FVector2D A = GuardPoint(i), B = GuardPoint((i + 1) % N);
			if (NearBridge(A) || NearBridge(B) || NearBridge(0.5 * (A + B))) { continue; }
			Kit::Member(Out[CB::Guard], TEXT("Pond guard"), FVector(A.X, A.Y, 0.5), FVector(B.X, B.Y, 0.5), FVector(0, 0, 1), 1.2, 0.05);
		}
	}

	// ------------------------------------------------------------------------------------------------ paths

	enum class ETerraceEnd : uint8 { None, West, East };

	/** A path of pebble mosaic along a centre line, edged with bluestone kerbs, on the ground. */
	void PathAlong(FChMeshes& Out, const TArray<FVector2D>& Centre, double Width, ETerraceEnd Meets)
	{
		FProfile Bed;
		Bed.bClosed = true;
		const double H = 0.5 * Width;
		Bed.Add(-H + 0.06, -0.06).Add(H - 0.06, -0.06).Add(H - 0.06, 0.02).Add(-H + 0.06, 0.02);
		for (const TArray<Kit::FFrame>& Run : SalonKit::PlanRuns(Centre, false, 12.0))
		{
			TArray<Kit::FFrame> R = Run;
			for (Kit::FFrame& F : R) { F.Origin.Z = Ground; }
			// Scribe both the paving and the two kerbs to the face they meet.
			// A square cut on the skew path would leave a wedge under the terrace.
			auto Meet = [](Kit::FFrame& End, const Kit::FFrame& Neighbour, double X)
			{
				const FVector D = Neighbour.Origin - End.Origin;
				check(FMath::Abs(D.X) > 1.e-6);
				End.Origin += D * ((X - End.Origin.X) / D.X);
				End.AxisA -= D * (End.AxisA.X / D.X);
			};
			if (Meets == ETerraceEnd::West && FVector2D(R.Last().Origin).Equals(Centre.Last())) { Meet(R.Last(), R[R.Num() - 2], CH::TerraceX0); }
			if (Meets == ETerraceEnd::East && FVector2D(R[0].Origin).Equals(Centre[0])) { Meet(R[0], R[1], CH::TerraceX1); }
			Kit::SweepSolid(Out[CB::GardenPebble], TEXT("Pebble path"), R, Bed);
			for (const double Side : {-1.0, 1.0})
			{
				FProfile K;
				K.bClosed = true;
				const double A0 = Side * (H - 0.06), A1 = Side * H;
				K.Add(FMath::Min(A0, A1), -0.08).Add(FMath::Max(A0, A1), -0.08).Add(FMath::Max(A0, A1), 0.035).Add(FMath::Min(A0, A1), 0.035);
				Kit::SweepSolid(Out[CB::BlueStone], TEXT("Path kerb"), R, K);
			}
		}
	}

	void Paths(FChMeshes& Out)
	{
		const TArray<TPair<const double (*)[2], int32>> Lines = {
			{GP::GardenPath0, GP::GardenPath0Count}, {GP::GardenPath1, GP::GardenPath1Count}, {GP::GardenPath2, GP::GardenPath2Count},
			{GP::GardenPath3, GP::GardenPath3Count}, {GP::GardenPath4, GP::GardenPath4Count}, {GP::GardenPath5, GP::GardenPath5Count},
			{GP::GardenPath6, GP::GardenPath6Count}};
		for (const auto& L : Lines)
		{
			const ETerraceEnd End = L.Key == GP::GardenPath0 ? ETerraceEnd::West :
				(L.Key == GP::GardenPath1 ? ETerraceEnd::East : ETerraceEnd::None);
			PathAlong(Out, Poly(L.Key, L.Value), 0.95, End);
		}
	}

	// ------------------------------------------------------------------------------------------------ the bridge

	/** A dressed horizontal stone. Round the *plan* corners of the footprint as well as the
	 * arrises. For a landing, Exposed selects the outside corner of the turn. All straight
	 * edges and their junctions with the quarter-rounds share positions and normals. */
	void DressedStone(Kit::FPart& Part, const TCHAR* Name, const FVector2D& Centre, const FVector2D& Half,
					 double Bottom, double Top, double Radius, double Edge, const FVector2D& Exposed = FVector2D::ZeroVector)
	{
		if (Half.X <= Edge || Half.Y <= Edge || Top - Bottom <= 2.0 * Edge) { return; }
		Part.Begin(Name);
		auto& M = Part.M;
		constexpr int32 Sides = 6, Rounds = 3, RingSize = 4 * (Sides + 1);
		const int32 Base = M.Positions.Num();
		for (int32 Row = 0; Row <= 2 * Rounds + 1; ++Row)
		{
			const bool bTop = Row > Rounds;
			const double Tilt = 0.5 * UE_DOUBLE_PI * (bTop ? Row - Rounds - 1 : Row - Rounds) / Rounds;
			const double NZ = FMath::Sin(Tilt), XY = FMath::Cos(Tilt);
			const double Z = (bTop ? Top - Edge : Bottom + Edge) + Edge * NZ;
			for (int32 Q = 0; Q < 4; ++Q)
			{
				const FVector2D Sign((Q == 0 || Q == 3) ? 1 : -1, Q < 2 ? 1 : -1);
				const bool bOutside = FVector2D::DotProduct(Sign, Exposed) > 1.5;
				const double R = FMath::Min(bOutside ? 0.092 : Radius, 0.95 * FMath::Min(Half.X, Half.Y));
				const FVector2D Corner = Centre + Sign * (Half - FVector2D(R, R));
				for (int32 i = 0; i <= Sides; ++i)
				{
					const double Angle = 0.5 * UE_DOUBLE_PI * (Q + double(i) / Sides);
					const FVector2D D(FMath::Cos(Angle), FMath::Sin(Angle));
					const FVector2D P = Corner + D * (R - Edge + Edge * XY);
					const FVector N(XY * D.X, XY * D.Y, NZ);
					// Unfold the eased edges in the plane of the deck, preserving UVs on vertical faces.
					M.Vertex(FVector(P, Z), N, Corner + D * (R - Edge + Top - Z));
				}
			}
		}
		const int32 Last = Base + (2 * Rounds + 1) * RingSize;
		const int32 Lo = M.Vertex(FVector(Centre, Bottom), -Kit::Zenith, Centre);
		const int32 Hi = M.Vertex(FVector(Centre, Top), Kit::Zenith, Centre);
		for (int32 i = 0; i < RingSize; ++i)
		{
			const int32 j = (i + 1) % RingSize;
			M.Tri(Lo, Base + i, Base + j);
			M.Tri(Hi, Last + i, Last + j);
			for (int32 Row = Base; Row < Last; Row += RingSize)
			{
				M.Quad(Row + i, Row + j, Row + j + RingSize, Row + i + RingSize);
			}
		}
	}

	void ZigzagBridge(FChMeshes& Out)
	{
		// Paired dressed granite slabs on capped piers. The projecting corners
		// of the landings are worn more heavily than their protected joints.
		Kit::FPart& G = Out[CB::Granite];
		const double Top = 0.1, Thick = 0.16, Half = CH::BridgeHalfWidth, Gap = 0.006, MaxSlab = 2.4;
		constexpr int32 NPts = UE_ARRAY_COUNT(CH::Bridge);
		int32 Count = 0;
		auto Pier = [&](const FVector2D& P, const FVector2D& Along, const FVector2D& Across, double HalfAlong, double HalfAcross)
		{
			// The cap stone under the deck, the post under it (axis-aligned: the bridge's runs are east-west or north-south).
			auto Box = [&](const TCHAR* Name, double HA, double HX, double Z0, double Z1)
			{
				const FVector2D E = Along.GetAbs() * HA + Across.GetAbs() * HX;
				DressedStone(G, Name, P, E, Z0, Z1, 0.061, 0.014);
			};
			Box(TEXT("Bridge pier cap"), HalfAlong, HalfAcross, Top - Thick - 0.12, Top - Thick);
			Box(TEXT("Bridge pier"), HalfAlong - 0.05, HalfAcross - 0.06, PondBed - 0.1, Top - Thick - 0.12);
		};
		for (int32 i = 0; i + 1 < NPts; ++i)
		{
			const FVector2D A(CH::Bridge[i][0], CH::Bridge[i][1]), B(CH::Bridge[i + 1][0], CH::Bridge[i + 1][1]);
			const FVector2D D = (B - A).GetSafeNormal(), N(-D.Y, D.X);
			// The run's slabs from landing to landing (or 0.4 m into the bank at the bridge's two ends).
			const FVector2D S0 = i == 0 ? A - D * 0.4 : A + D * (Half + Gap), S1 = i + 2 == NPts ? B + D * 0.4 : B - D * (Half + Gap);
			// When two landings touch, S1 precedes S0 by the two clearances.
			// A distance here would create a reversed sliver intersecting the landing.
			const double Len = FVector2D::DotProduct(S1 - S0, D);
			const int32 Pieces = Len > 0.05 ? FMath::CeilToInt32(Len / MaxSlab) : 0;
			for (int32 p = 0; p < Pieces; ++p)
			{
				const FVector2D P0 = S0 + D * (Len * p / Pieces + (p > 0 ? 0.5 * Gap : 0.0));
				const FVector2D P1 = S0 + D * (Len * (p + 1) / Pieces - (p + 1 < Pieces ? 0.5 * Gap : 0.0));
				for (const double Side : {-1.0, 1.0})
				{
					const double Lift = 0.0025 * ((Count++ * 7) % 3) - 0.0025;   // laid stone: never quite one plane
					const FVector2D Mid = 0.5 * (P0 + P1) + N * (Side * 0.25 * (Gap + 2.0 * Half));
					const FVector2D Extent = 0.5 * (P1 - P0).GetAbs() + N.GetAbs() * (0.5 * Half - 0.25 * Gap);
					DressedStone(G, TEXT("Bridge slab"), Mid, Extent, Top - Thick, Top + Lift, 0.026, 0.012);
				}
				if (p + 1 < Pieces) { Pier(S0 + D * (Len * (p + 1) / Pieces), D, N, 0.2, Half - 0.02); }
			}
			// Mitre the two sides around each right-angle bend. Stopping the guard at
			// the centre of the landing put the inner rail directly across the next span.
			auto SideOffset = [&](int32 PointIndex, int32 Span)
			{
				if (PointIndex == 0 || PointIndex == NPts - 1) { return N; }
				const FVector2D Corner(CH::Bridge[PointIndex][0], CH::Bridge[PointIndex][1]);
				const FVector2D Other(CH::Bridge[PointIndex + Span][0], CH::Bridge[PointIndex + Span][1]);
				const FVector2D Along = (Other - Corner).GetSafeNormal() * double(Span);
				const FVector2D Next(-Along.Y, Along.X);
				return (N + Next) / (1.0 + FVector2D::DotProduct(N, Next));
			};
			for (const double S : {-1.0, 1.0})
			{
				const FVector2D Start = A + SideOffset(i, -1) * ((Half + 0.02) * S);
				const FVector2D End = B + SideOffset(i + 1, 1) * ((Half + 0.02) * S);
				Kit::Member(Out[CB::Guard], TEXT("Bridge guard"), FVector(Start, 0.6), FVector(End, 0.6),
							Kit::Zenith, 1.0, 0.04);
			}
		}
		// The landings at the turns: one square stone each, on its own pier.
		for (int32 k = 1; k + 1 < NPts; ++k)
		{
			const FVector2D P(CH::Bridge[k][0], CH::Bridge[k][1]);
			const FVector2D Before(CH::Bridge[k - 1][0], CH::Bridge[k - 1][1]);
			const FVector2D After(CH::Bridge[k + 1][0], CH::Bridge[k + 1][1]);
			const FVector2D Outward = (P - Before).GetSafeNormal() + (P - After).GetSafeNormal();
			FVector2D Low = P - FVector2D(Half, Half), High = P + FVector2D(Half, Half);
			for (const FVector2D& Neighbour : {Before, After})
			{
				const FVector2D Delta = Neighbour - P;
				if (Delta.Size() <= 2.0 * Half + Gap)
				{
					const FVector2D Trim = Delta.GetSafeNormal() * (Gap * 0.5);
					Low -= Trim.ComponentMin(FVector2D::ZeroVector);
					High -= Trim.ComponentMax(FVector2D::ZeroVector);
				}
			}
			DressedStone(G, TEXT("Bridge landing"), 0.5 * (Low + High), 0.5 * (High - Low),
						Top - Thick, Top + 0.0015 * (k % 2), 0.029, 0.014, Outward);
			Pier(P, FVector2D(1, 0), FVector2D(0, 1), Half - 0.02, Half - 0.02);
		}
	}

	// ------------------------------------------------------------------------------------------------ the buildings

	/** The covered walk along the house's wall: a single slope from the wall down to chestnut columns on the garden side. */
	FHallSpec Walk()
	{
		FHallSpec H;
		H.Name = TEXT("Covered walk");
		H.L = Frame(CH::WalkColX, CH::WalkY1, 0, -1, -1, 0);        // u north along the wall, v west to it
		H.U0 = 0.0; H.U1 = CH::WalkY1 - CH::WalkY0;
		H.GableT = 0.0; H.bGableWalls = false;
		H.ColU.Empty();
		for (double U = 0.3; U < H.U1; U += 2.7) { H.ColU.Add(U); }
		H.Floor = 0.15; H.ColH = 2.1; H.ColD = 0.2;
		H.PurlinV = {0.0, 1.25};
		H.Rise = {0.45};
		H.Ridge = ERidge::None; H.Tiles = ChenghuaiRoof::ETiles::He;
		H.bBackWall = false; H.bSealedBack = false; H.EaveFront = 0.55; H.EaveBack = 0.06;
		for (int32 i = 0; i + 1 < H.ColU.Num(); ++i) { H.Bays.Add(EBay::Open); }
		H.bPainted = false; H.bRafterEnds = false; H.TimberPart = CB::Chestnut;
		H.FloorPart = CB::GardenTile; H.FloorModule = ChenghuaiFloor::SquareModule;
		H.PlatformPart = CB::BlueStone;
		H.PlatformFront = -0.15; H.PlatformBack = 1.28; H.PlatformU0 = -0.1; H.PlatformU1 = H.U1 + 0.1;
		H.RoofU0 = -0.3; H.RoofU1 = H.U1 + 0.3;
		return H;
	}

	FHallSpec FlowerHall()
	{
		FHallSpec H;
		H.Name = TEXT("Flower hall");
		H.L = Frame(6.6, CH::FlowerHallS, 1, 0, 0, -1);              // faces south onto its terrace
		H.U0 = 0.0; H.U1 = 8.1; H.GableT = 0.4;
		H.ColU = {0.4, 2.4, 5.7, 7.7};
		H.Floor = 0.45; H.PlatformFront = -0.3; H.PlatformBack = 3.95; H.PlatformU0 = -0.05; H.PlatformU1 = 8.15;
		H.ColH = 3.0; H.ColD = 0.24;
		H.PurlinV = {0.0, 1.15, 1.625, 2.125, 2.6, 3.75};
		H.Rise = {0.5, 0.75, 0.0, -0.75, -0.5};
		H.bRolled = true; H.Tiles = ChenghuaiRoof::ETiles::He; H.Ridge = ERidge::Rolled;
		H.bBackWall = true; H.BackWallV0 = 3.6; H.BackWallV1 = 3.9; H.bSealedBack = false; H.EaveFront = 0.96; H.EaveBack = 0.84;
		H.Bays = {EBay::Doors, EBay::DoorsOpen, EBay::Doors};
		// Its 长窗 in the gardens' own lattice: cracked ice in the side bays, the lantern (灯景) in the open middle one.
		H.Lattice = int32(ELattice::IceCrack); H.LatticeOpenBay = int32(ELattice::Lantern);
		H.bPainted = false; H.bRafterEnds = false; H.TimberPart = CB::Chestnut;
		H.WallPart = CB::PlasterWhite; H.BaseCourse = CB::BrickFine;
		H.FloorPart = CB::GardenTile; H.FloorModule = ChenghuaiFloor::SquareModule;
		H.PlatformPart = CB::BlueStone;
		return H;
	}

	FHallSpec WaterPavilion()
	{
		FHallSpec H;
		H.Name = TEXT("Water pavilion");
		H.L = Frame(13.3, CH::WaterPavY1, 0, -1, 1, 0);              // faces west over the pond: u north, v east
		H.U0 = 0.0; H.U1 = 4.5;
		H.GableT = 0.0; H.bGableWalls = false;
		H.ColU = {0.3, 4.2};
		H.Floor = 0.35; H.ColH = 2.6; H.ColD = 0.2;
		H.PurlinV = {0.0, 1.05, 1.75, 2.8};
		H.Rise = {0.55, 0.0, -0.55};
		H.bRolled = true; H.Tiles = ChenghuaiRoof::ETiles::He; H.Ridge = ERidge::Rolled;
		H.bBackWall = false; H.bSealedBack = false; H.bBackColumns = true; H.EaveFront = 0.9; H.EaveBack = 0.1;
		H.Bays = {EBay::Open};
		H.bPainted = false; H.bRafterEnds = false; H.TimberPart = CB::Chestnut;
		H.FloorPart = CB::GardenTile; H.FloorModule = ChenghuaiFloor::SquareModule;
		H.PlatformPart = CB::BlueStone;
		H.PlatformFront = -0.3; H.PlatformBack = 3.1; H.PlatformU0 = -0.05; H.PlatformU1 = 4.55;
		H.RoofU0 = -0.55; H.RoofU1 = 5.05;
		return H;
	}

	/** Two full-width treads bedded on one waterside plinth. The upper stone
	 * stands beside the lower one, with a filled joint under its arris.
	 * The lower foundation continues through the bank and into the pond bed. */
	void WaterStair(Kit::FPart& Stone)
	{
		constexpr double X = CH::WaterStairX, W = CH::WaterStairHalf;
		constexpr double Y = CH::TerraceY1, End = CH::WaterStairY;
		auto Block = [&](const TCHAR* Name, double HalfWidth, double Y0, double Y1, double Base, double Top, double Corner, double Edge)
		{
			DressedStone(Stone, Name, FVector2D(X, 0.5 * (Y0 + Y1)), FVector2D(HalfWidth, 0.5 * (Y1 - Y0)),
				Base, Top, Corner, Edge);
		};
		auto Bed = [&](double Width, double A, double B, double Z0, double Z1)
		{
			Kit::Box(Stone, TEXT("Lime pointing"), FVector(X - Width, A, Z0), FVector(X + Width, B, Z1));
		};
		Block(TEXT("Water stair footing"), W - 0.006, Y + 0.002, End - 0.006, PondBed - 0.040, -0.442, 0.029, 0.008);
		Bed(W - 0.040, Y + 0.032, End - 0.052, -0.442, -0.436);
		Block(TEXT("Water stair plinth"), W - 0.022, Y + 0.010, End - 0.034, -0.436, -0.033, 0.024, 0.007);
		Bed(W - 0.040, Y + 0.032, End - 0.052, -0.033, -0.028);
		for (int32 K = 0; K < 2; ++K)
		{
			const double Back = Y + K * CH::WaterTread;
			const double Top = 0.20 - 0.10 * K;
			Bed(W - 0.030, Back, Back + 0.003, -0.012, Top - 0.012);
			Block(TEXT("Terrace step"), W, Back + 0.003, Back + CH::WaterTread, -0.028, Top,
				K ? 0.027 : 0.019, K ? 0.011 : 0.008);
		}
	}

	/** One raking return where the east end of the stair meets the broken
	 * bank. The short facets fit the surveyed rock, with a 12 mm open margin
	 * to the terrace and stair. Dimensions below are offsets in millimetres. */
	void WaterStairReturn(Kit::FPart& G)
	{
		const FVector2D Origin(CH::WaterStairX + CH::WaterStairHalf, CH::TerraceY1);
		const FVector2D Rim[] = {
			{12, 32}, {29, 12}, {297, 12}, {331, 51}, {331, 278}, {301, 303}, {92, 360}, {35, 370}, {12, 318}
		};
		const FVector2D Centre(163, 172);
		const FVector2D Fall(0.035, -0.18);
		G.Begin(TEXT("Water stair return"));
		auto& M = G.M;
		auto Ring = [&](double Inset, double Drop, bool bFoot = false)
		{
			TArray<FVector> Row;
			for (const FVector2D& P : Rim)
			{
				const FVector2D Q = P + Inset * (Centre - P);
				const double Z = bFoot ? -130.0 : 128.0 + FVector2D::DotProduct(Fall, Q) - Drop;
				Row.Emplace(Origin + Q * 0.001, Z * 0.001);
			}
			return Row;
		};
		TArray<FVector> Low = Ring(0.0, 0.0, true);
		M.Poly(Low, -Kit::Zenith);
		// Three shallow planes break the edge. Keep the contact under the soil horizontal.
		for (const FVector2D Cut : {FVector2D(0.0, 16.0), FVector2D(0.016, 7.0), FVector2D(0.044, 2.0), FVector2D(0.095, 0.0)})
		{
			TArray<FVector> High = Ring(Cut.X, Cut.Y);
			for (int32 I = 0; I < Low.Num(); ++I)
			{
				const int32 J = (I + 1) % Low.Num();
				const FVector Normal = FVector::CrossProduct(Low[J] - Low[I], High[I] - Low[I]).GetSafeNormal();
				M.Rect(Low[I], Low[J], High[J], High[I], Normal);
			}
			Low = MoveTemp(High);
		}
		M.Poly(Low, FVector(-Fall, 1.0).GetSafeNormal());
	}

	/** The flower hall's 月台. A packed core bears the paving. Each side has a
	 * footing, a retaining course (侧塘) and a cap (阶沿). Stagger the heads
	 * of successive courses and keep the middle cap wider than the stair. */
	void Terrace(FChMeshes& Out)
	{
		Kit::FPart& G = Out[CB::Granite];
		// Keep the bridge and stair first in the cutting list when the paving changes.
		WaterStair(G);

		constexpr double West = CH::TerraceX0, East = CH::TerraceX1;
		constexpr double Back = CH::TerraceY0, Front = CH::TerraceY1;
		constexpr double FootBack = Back + 0.050;  // the hall's footing projects this far
		constexpr double Face = 0.22, Coping = 0.30, Joint = 0.003;
		constexpr double North = Back + Joint, South = Front - Coping - Joint;
		constexpr double Left = West + Coping + Joint, Right = East - Coping - Joint;

		auto Block = [&](const TCHAR* Name, double A, double B, double C, double D, double Lo, double Hi, double Edge)
		{
			DressedStone(G, Name, FVector2D((A + B) * 0.5, (C + D) * 0.5),
				FVector2D((B - A) * 0.5, (D - C) * 0.5), Lo, Hi, 3.5 * Edge, Edge);
		};
		auto Lime = [&](double A, double B, double C, double D, double Lo, double Hi)
		{
			Kit::Box(G, TEXT("Lime pointing"), FVector(A, C, Lo), FVector(B, D, Hi));
		};
		// A run closes on its two ends. Head joints stand just below the walking face.
		auto Course = [&](const TCHAR* Name, const TArray<double>& Ends, double C, double D, double Lo, double Hi, double Edge)
		{
			double A = Ends[0];
			for (int32 K = 1; K < Ends.Num(); ++K)
			{
				const bool bJoint = K + 1 < Ends.Num();
				const double B = Ends[K] - (bJoint ? 0.5 * Joint : 0.0);
				Block(Name, A, B, C, D, Lo, Hi, Edge);
				if (bJoint) { Lime(B, B + Joint, C + 0.002, D - 0.002, Lo, Hi - 0.0005); }
				A = B + Joint;
			}
		};
		auto Returns = [&](const TCHAR* Name, double Width, double C, double Lo, double Hi, double Edge)
		{
			for (double A : {West, East - Width})
			{
				Block(Name, A, A + Width, C, Front - Width - Joint, Lo, Hi, Edge);
				Lime(A + 0.002, A + Width - 0.002, Front - Width - Joint, Front - Width, Lo, Hi - 0.0005);
			}
		};

		// The bottom 130 mm stops against the hall footing. The course above
		// returns over the projection. Leave all three stone faces outside the fill.
		Kit::FPart& Earth = Out[CB::GardenGround];
		Kit::Box(Earth, TEXT("Terrace core"), FVector(West + Face, FootBack, -0.10), FVector(East - Face, Front - Face, 0.164));
		Kit::Box(Earth, TEXT("Terrace core"), FVector(West + Face, Back, 0.03), FVector(East - Face, FootBack, 0.164));
		Course(TEXT("Terrace footing"), {West, West + 1.5, East - 1.5, East}, Front - Face, Front, -0.1, 0.03, 0.002);
		Returns(TEXT("Terrace footing"), Face, FootBack, -0.1, 0.03, 0.002);
		Lime(West + 0.002, East - 0.002, Front - Face, Front - 0.002, 0.03, 0.034);
		for (double A : {West, East - Face}) { Lime(A, A + Face, Back, Front - Face, 0.03, 0.034); }
		Course(TEXT("Terrace face"), {West, West + 1.20, CH::WaterStairX, East - 1.20, East},
			   Front - Face, Front, 0.034, 0.164, 0.0025);
		Returns(TEXT("Terrace face"), Face, Back, 0.034, 0.164, 0.0025);
		Lime(West + 0.002, East - 0.002, Back, Front - 0.002, 0.164, 0.170);

		// A 300 mm band frames a pair of broken-bond rows of 地坪石.
		constexpr double HalfCap = CH::WaterStairHalf + 0.15;
		Course(TEXT("Terrace cap"), {West, CH::WaterStairX - HalfCap, CH::WaterStairX + HalfCap, East},
			   Front - Coping, Front, 0.17, 0.30, 0.0045);
		Returns(TEXT("Terrace cap"), Coping, North, 0.17, 0.30, 0.0035);
		constexpr double Mid = 0.5 * (North + South), Bay = (Right - Left) / 3.0;
		Course(TEXT("Terrace paving"), {Left, Left + 0.5 * Bay, CH::WaterStairX, Right - 0.5 * Bay, Right},
			   North, Mid - 0.5 * Joint, 0.17, 0.30, 0.0016);
		Course(TEXT("Terrace paving"), {Left, Left + Bay, Right - Bay, Right},
			   Mid + 0.5 * Joint, South, 0.17, 0.30, 0.0016);
		Lime(West + 0.002, East - 0.002, Back, North, 0.17, 0.2995);
		Lime(Left - Joint, Left, North, South, 0.17, 0.2995);
		Lime(Right, Right + Joint, North, South, 0.17, 0.2995);
		Lime(Left, Right, Mid - 0.5 * Joint, Mid + 0.5 * Joint, 0.17, 0.2995);
		Lime(Left - Joint, Right + Joint, South, South + Joint, 0.17, 0.2995);
		WaterStairReturn(G);
	}

	/**
	 * 遊目: the twelve 书条石 set in the walk's wall (the house's east wall, its garden face at x 2.3), two to a bay in
	 * the six bays without a lattice window, read from the moon gate back to the gate (north to south, right to left as
	 * you face the wall). Each 0.9 × 0.32 m, 3 cm proud, its face an atlas cell (T_ch_shutiao: 3 × 4 cells, left to
	 * right, top to bottom, in reading order); the edges arrised.
	 */
	void EngravedStones(FChMeshes& Out)
	{
		const double Bays[6] = {-53.4, -42.6, -39.9, -37.2, -34.5, -29.1};   // each bay's north column, 2.7 m to the next
		const double W = 0.9, H = 0.32, X0 = CH::WalkX0 - 0.01, X1 = CH::WalkX0 + 0.03, Z0 = 0.15 + 1.02;
		Kit::FPart& P = Out[CB::Engraved];
		int32 k = 0;
		for (double B : Bays)
		{
			for (int32 j = 0; j < 2; ++j, ++k)
			{
				// Viewed facing west: the reader's right is north (−y), so the text's start is at the stone's north end.
				const double YN = B + 0.35 + j * (W + 0.3), YS = YN + W;
				Kit::Box(P, TEXT("Engraved stone body"), FVector(X0, YN, Z0), FVector(X1 - 0.0008, YS, Z0 + H));
				// The face: its cell of the atlas.
				// (Round 11b: the atlas is 4096 square now, the stones' 1360 × 484 cells at its top left.)
				const double CW = 1360.0 / 4096.0, CH4 = 484.0 / 4096.0, CU = (k % 3) * CW, CV = (k / 3) * CH4;
				P.Begin(TEXT("Engraved stone face"), false, TEXT("Engraved stone body"));
				Kit::FMeshData& M = P.M;
				const FVector N(1, 0, 0);
				const int32 A = M.Vertex(FVector(X1, YN, Z0 + H), N, FVector2D(CU + CW, CV));
				const int32 Bv = M.Vertex(FVector(X1, YS, Z0 + H), N, FVector2D(CU, CV));
				const int32 C = M.Vertex(FVector(X1, YS, Z0), N, FVector2D(CU, CV + CH4));
				const int32 D = M.Vertex(FVector(X1, YN, Z0), N, FVector2D(CU + CW, CV + CH4));
				M.Quad(A, Bv, C, D);
			}
		}
	}

	// The three lengths of the existing front footing span the open water.
	// Carry both of their joints and both timber posts down to the pond bed.
	void BuildWaterPavilion(FChMeshes& Out)
	{
		const FHallSpec H = WaterPavilion();
		TArray<double> Seats;
		BuildHall(Out, H, &Seats);
		Seats.Append(H.ColU);
		Seats.Sort();
		Kit::FPart& G = Out[CB::Granite];
		constexpr double Soffit = -0.10, Top = Soffit - 0.006;
		const FVector2D Half(0.20, 0.13);
		for (const double U : Seats)
		{
			const FVector2D Centre(H.L.P(U, H.PlatformFront + 0.19, 0.0));
			DressedStone(G, TEXT("Water pavilion pier"), Centre, Half, PondBed - 0.06, Top, 0.017, 0.004);
			// The lime pad sits just inside the dressed edges on all four faces.
			const FVector2D Pad(0.186, 0.116);
			Kit::Box(G, TEXT("Lime pointing"), FVector(Centre - Pad, Top), FVector(Centre + Pad, Soffit));
		}
	}

	void BuildGarden(FChMeshes& Out)
	{
		EngravedStones(Out);
		Walls(Out);
		GroundAndPond(Out);
		Paths(Out);
		ZigzagBridge(Out);
		BuildHall(Out, Walk());
		BuildHall(Out, FlowerHall());
		Terrace(Out);
		BuildWaterPavilion(Out);
		ChenghuaiRockery::BuildRockery(Out);
	}
}

namespace ChenghuaiBuild
{
	void BuildGarden(FChMeshes& Out) { ChenghuaiGardenBuild::BuildGarden(Out); }

	void GardenLights(TArray<FChLight>& Out) {}
}
