#include "Chenghuai/ChenghuaiRoof.h"

namespace ChenghuaiRoof
{
	namespace Kit = ChenghuaiKit;
	using Kit::FMeshData;

	namespace ChenghuaiRoofImpl
	{
		constexpr double LipRun = 0.004;
		constexpr double UpperSlack = 0.012;   // an upper tile runs this far past the lower ones at a cut, so their ends never share a plane

		/** A tile's section: (across, height over the bed), counter-clockwise; which points step with the courses. */
		struct FTileShape
		{
			TArray<FVector2D> P;
			TArray<bool> bTop;
			TArray<bool> bSmooth;
		};

		/** A low relief leaf pressed into the wet clay. Two curved sides meet on a raised vein.
		 * The bottom lies just inside the support. Distances are in metres. */
		void Leaf(FPart& Part, const FVector& Foot, const FVector& Tip, const FVector& Face, double Width, double Rise)
		{
			Part.Begin(TEXT("Pressed leaf"));
			FMeshData& M = Part.M;
			const FVector Along = Tip - Foot;
			const FVector Across = FVector::CrossProduct(Along, Face).GetSafeNormal();
			TArray<FVector> Outline;
			TArray<int32> Edge;
			const int32 Middle = M.Vertex(Foot + Along * 0.48 + Rise * Face, Face, SalonKit::FaceUV(Foot + Along * 0.48, Face));
			for (int32 k = 0; k < 10; ++k)
			{
				const double Side = k < 5 ? 1.0 : -1.0;
				const double T = k < 5 ? k * 0.2 : (10 - k) * 0.2;
				const double Radius = Width * FMath::Sin(T * UE_DOUBLE_PI) * (1.12 - 0.25 * T);
				const FVector P = Foot + Along * T + Across * (Side * Radius);
				const FVector N = k == 0 || k == 5 ? Face + Along.GetSafeNormal() * (T - 0.5) : Face + Across * (0.9 * Side);
				Outline.Add(P);
				Edge.Add(M.Vertex(P, N, SalonKit::FaceUV(P, Face)));
			}
			for (int32 k = 0; k < Edge.Num(); ++k) { M.Tri(Edge[k], Edge[(k + 1) % Edge.Num()], Middle); }
			M.Poly(Outline, -Face);
		}

		/** Grey clay eave disc (瓦当). A rounded cord encloses a recessed field with the lotus in relief.
		 * Project the frontal faces in their own plane. Lathe UVs converge to a point at the hub. */
		void RoundEnd(FPart& Part, const FVector& Origin, const FVector& Face, double R, double Thickness, double Seed)
		{
			FMeshData& M = Part.M;
			const int32 First = M.Positions.Num();
			const FVector Across = FVector::CrossProduct(Face, Kit::Zenith).GetSafeNormal();
			const FVector Up = FVector::CrossProduct(Across, Face);
			const double T = Thickness;
			FProfile Disc;
			Disc.Add(0, 0).Add(R - 0.003, 0).Add(R, 0.003, true).Add(R, T - 0.002, true)
				.Add(R - 0.003, T + 0.002, true).Add(R - 0.008, T + 0.002, true)
				.Add(R - 0.011, T - 0.004, true).Add(R - 0.014, T - 0.005)
				.Add(0.012, T - 0.005).Add(0.009, T, true).Add(0, T + 0.001);
			Kit::Lathe(Part, TEXT("End tile"), Origin, Face, Disc, 28, R);
			const int32 End = M.Positions.Num();
			// Petals pressed by one mould, as on the gate. The ring remains legible from the ground.
			for (int32 j = 0; j < 7; ++j)
			{
				const double Angle = 2.0 * UE_DOUBLE_PI * j / 7.0;
				const FVector D = Up * FMath::Cos(Angle) + Across * FMath::Sin(Angle);
				const FVector Back = Origin + Face * (T - 0.0056);
				Leaf(Part, Back + D * (0.16 * R), Back + D * (0.77 * R), Face, 0.132 * R, 0.0065);
			}
			M.Paint(First, FColor::White);
			for (int32 i = First; i < M.Positions.Num(); ++i)
			{
				const FVector P = M.Positions[i] * 0.01 - Origin;
				const double D = FVector::DotProduct(P, Face);
				const double X = FVector::DotProduct(P, Across), Z = FVector::DotProduct(P, Up);
				const double Radius = FMath::Sqrt(X * X + Z * Z);
				if (i >= End || FMath::Abs(FVector::DotProduct(M.Normals[i], Face)) > 0.35)
				{
					M.UVs[i] = FVector2D(Seed + X, Z + 0.1);
				}
				const bool bHollow = i < End && Radius < R - 0.012 && D < T - 0.003;
				const int32 Value = bHollow ? 152 : i >= End ? 238 : 224;
				M.Colors[i] = FColor(Value, Value, Value, 255);
			}
		}

		/** A hanging pan end (滴水). Soft shoulders lead water to the small nose. The border and
		 * recessed field are part of one solid so the profile also reads from below. */
		void DripEnd(FPart& Part, const FVector& Origin, const FVector& Across, const FVector& Face,
					 double W, double Side, double Shoulder, double Point, double Depth, double Seed)
		{
			Part.Begin(TEXT("Drip tile"));
			FMeshData& M = Part.M;
			const int32 First = M.Positions.Num();
			const FVector Up = Kit::Zenith;
			TArray<FVector2D> Outline;
			for (int32 k = 0; k <= 8; ++k)
			{
				const double X = 1.0 - k * 0.25;
				Outline.Add(FVector2D(W * X, 0.024 + 0.030 * X * X));
			}
			const double Z = 0.054 - Side;
			const FVector2D Left[] = {{-W, Z}, {-W * 0.92, -0.022}, {-W * 0.79, -Shoulder},
				{-W * 0.61, -Shoulder - 0.012}, {-W * 0.32, -Point * 0.77}, {-W * 0.15, -Point * 0.87}, {-W * 0.04, -Point}};
			for (const FVector2D& P : Left) { Outline.Add(P); }
			for (int32 i = UE_ARRAY_COUNT(Left) - 1; i >= 0; --i) { Outline.Add(FVector2D(-Left[i].X, Left[i].Y)); }

			// Four concentric outlines form a narrow rounded lip, with the centre pressed back.
			const FVector2D Centre(0.0, -Point * 0.31);
			auto Scaled = [&](const FVector2D& P, double Scale) { return Centre + (P - Centre) * Scale; };
			auto UV = [&](const FVector& P)
			{
				return FVector2D(Seed + FVector::DotProduct(P - Origin, Across), (P - Origin).Z);
			};
			constexpr double Inset = 0.815;
			TArray<FVector2D> Field;
			for (const FVector2D& P : Outline) { Field.Add(Scaled(P, Inset)); }
			Kit::Planar(M, Outline, {}, Origin - Face * 0.006, Across, Up, -Face, UV);
			Kit::Planar(M, Field, {}, Origin + Face * Depth, Across, Up, Face, UV);
			M.Paint(First, FColor(187, 187, 187, 255));
			const int32 Border = M.Positions.Num();
			const FVector2D Bands[] = {{1.0, -0.006}, {1.0, Depth + 0.001}, {0.947, Depth + 0.0045},
				{0.873, Depth + 0.0045}, {Inset, Depth}};
			for (int32 j = 0; j + 1 < int32(UE_ARRAY_COUNT(Bands)); ++j)
			{
				for (int32 k = 0; k < Outline.Num(); ++k)
				{
					const FVector2D& A = Outline[k];
					const FVector2D& B = Outline[(k + 1) % Outline.Num()];
					const FVector2D E = (B - A).GetSafeNormal();
					const FVector SideN = (Across * E.Y - Up * E.X).GetSafeNormal();
					const FVector N = j == 0 ? SideN : (Face + SideN * (j == 1 ? 0.57 : j == 2 ? 0.0 : -0.65)).GetSafeNormal();
					const int32 Base = M.Positions.Num();
					for (int32 q = 0; q < 4; ++q)
					{
						const FVector2D Band = Bands[q >= 2 ? j + 1 : j];
						const FVector2D XY = Scaled(q == 0 || q == 3 ? A : B, Band.X);
						const FVector V = Origin + XY.X * Across + XY.Y * Up + Band.Y * Face;
						M.Vertex(V, N, j == 0 ? SalonKit::FaceUV(V, N) : UV(V));
					}
					M.Quad(Base, Base + 1, Base + 2, Base + 3);
				}
			}
			const FVector Root = Origin + (Depth - 0.0006) * Face - Point * 0.66 * Up;
			for (int32 k = -2; k <= 2; ++k)
			{
				const double S = 0.5 * k;
				const FVector Tip = Root + W * 0.62 * S * Across + Point * (0.71 - 0.35 * S * S) * Up;
				Leaf(Part, Root + 0.008 * S * Across, Tip, Face, 0.009, 0.0042);
			}
			M.Paint(Border, FColor(227, 227, 227, 255));
		}

		/** The simpler butterfly roofs (合瓦) alternate a concave edge and a convex one.
		 * Each clay lip follows the pan's curve instead of ending in a flat triangular tooth. */
		void ButterflyEnd(FPart& Part, const FVector& Origin, const FVector& Across, const FVector& Face, double Half, bool bUpper)
		{
			const double W = Half + 0.004;
			const double Front = bUpper ? 0.028 : 0.015;
			auto Crown = [bUpper](double X)
			{
				return bUpper ? 0.091 - 0.035 * X * X : 0.024 + 0.030 * X * X;
			};
			auto Band = [&](double A, double B, double Extent, double Back, double Depth)
			{
				TArray<FVector2D> Path;
				constexpr int32 N = 8;
				for (int32 k = 0; k <= 2 * N + 1; ++k)
				{
					const int32 j = k <= N ? k : 2 * N + 1 - k;
					const double X = Extent * (1.0 - 2.0 * j / N);
					Path.Add(FVector2D(W * X, Crown(X) - (k <= N ? A : B)));
				}
				Kit::Extrude(Part, TEXT("Scalloped eave tile"), Path, Origin, Across, Kit::Zenith, Face, Back, Depth);
			};
			FMeshData& M = Part.M;
			const int32 First = M.Positions.Num();
			const double Height = bUpper ? 0.074 : 0.065;
			Band(0.0, Height, 1.0, -0.005, Front);
			M.Paint(First, FColor(193, 193, 193, 255));
			const int32 Relief = M.Positions.Num();
			Band(0.002, 0.009, 0.99, Front - 0.001, Front + 0.003);
			Band(Height - 0.009, Height - 0.002, 0.99, Front - 0.001, Front + 0.003);
			if (bUpper)
			{
				const FVector Base = Origin + (Front - 0.0004) * Face;
				for (int32 k = -2; k <= 2; ++k)
				{
					const double S = 0.5 * k;
					const FVector Foot = Base + Across * (0.023 * S) + Kit::Zenith * 0.030;
					const FVector Tip = Base + Across * (0.084 * S) + Kit::Zenith * (0.080 - 0.046 * S * S);
					Leaf(Part, Foot, Tip, Face, 0.008, 0.0042);
				}
			}
			M.Paint(Relief, FColor(225, 225, 225, 255));
		}

		/** A lower pan (concave, laid in the bed), its edges 3 cm up. */
		FTileShape PanShape(double Half)
		{
			FTileShape T;
			T.P = {FVector2D(-Half, -0.01), FVector2D(Half, -0.01)};
			T.bTop = {false, false};
			T.bSmooth = {false, false};
			constexpr int32 N = 4;
			for (int32 k = 0; k <= N; ++k)
			{
				const double O = Half * (1.0 - 2.0 * k / N);
				T.P.Add(FVector2D(O, 0.02 + 0.03 * FMath::Square(O / Half)));
				T.bTop.Add(true);
				T.bSmooth.Add(k > 0 && k < N);
			}
			return T;
		}

		/** A half-round cover (筒瓦) over the joint between two pans. */
		FTileShape CoverShape(double Half)
		{
			FTileShape T;
			T.P = {FVector2D(-Half, 0.03), FVector2D(Half, 0.03)};
			T.bTop = {false, false};
			T.bSmooth = {false, false};
			constexpr int32 N = 6;
			for (int32 k = 0; k <= N; ++k)
			{
				const double O = Half * (1.0 - 2.0 * k / N);
				T.P.Add(FVector2D(O, 0.045 + 0.05 * FMath::Sqrt(FMath::Max(0.0, 1.0 - FMath::Square(O / Half)))));
				T.bTop.Add(true);
				T.bSmooth.Add(k > 0 && k < N);
			}
			return T;
		}

		/** An upper pan of a butterfly roof (合瓦), face down over the joint: a flat arch resting on the pans' edges. */
		FTileShape UpperPanShape(double Half)
		{
			FTileShape T;
			T.P = {FVector2D(-Half, 0.035), FVector2D(Half, 0.035)};
			T.bTop = {false, false};
			T.bSmooth = {false, false};
			constexpr int32 N = 4;
			for (int32 k = 0; k <= N; ++k)
			{
				const double O = Half * (1.0 - 2.0 * k / N);
				T.P.Add(FVector2D(O, 0.05 + 0.035 * (1.0 - FMath::Square(O / Half))));
				T.bTop.Add(true);
				T.bSmooth.Add(k > 0 && k < N);
			}
			return T;
		}
	}

	using namespace ChenghuaiRoofImpl;

	void TileRow(FPart& Part, const FSlope& Slope, double Centre, bool bUpper, const FTileStyle& Style, double DFrom, double DTo)
	{
		const FTileShape Shape = !bUpper ? PanShape(Style.PanHalf) : (Style.Kind == ETiles::Tong ? CoverShape(Style.TopHalf) : UpperPanShape(Style.TopHalf));
		const double CourseLength = bUpper ? Style.TopCourse : Style.PanCourse;
		const double LipRise = Style.Lip;
		const int32 NP = Shape.P.Num();
		const double Slack = bUpper ? UpperSlack : 0.0;
		const double From = DFrom - Slack, To = DTo + Slack;
		TArray<double> Lo, Hi;
		TArray<FVector2D> LoCut, HiCut;
		double Longest = 0.0;
		for (int32 j = 0; j < NP; ++j)
		{
			double L = From, H = To;
			FVector2D CL = FVector2D::ZeroVector, CH = FVector2D::ZeroVector;
			const FVector2D P0 = Slope.Origin + Slope.SDir * (Centre + Shape.P[j].X);
			for (const FVector& Lim : Slope.Limits)
			{
				const FVector2D C(Lim.X, Lim.Y);
				const double CD = FVector2D::DotProduct(C, Slope.DDir), Rhs = Lim.Z + Slack * C.Size() - FVector2D::DotProduct(C, P0);
				if (CD > 1e-12 && Rhs / CD < H) { H = Rhs / CD; CH = C; }
				else if (CD < -1e-12 && Rhs / CD > L) { L = Rhs / CD; CL = C; }
				else if (FMath::Abs(CD) <= 1e-12 && Rhs < 0.0) { H = L - 1.0; }
			}
			if (H < L) { L = H = FMath::Clamp(H, From, To); }
			Lo.Add(L);
			Hi.Add(H);
			LoCut.Add(CL);
			HiCut.Add(CH);
			Longest = FMath::Max(Longest, H - L);
		}
		if (Longest < 0.06) { return; }

		// Length along the row's centre line, for the courses and the V of the UVs.
		const int32 NA = FMath::Max(8, FMath::CeilToInt32((To - From) / 0.02));
		TArray<double> AD, AL;
		for (int32 a = 0; a <= NA; ++a)
		{
			const double D = From + (To - From) * a / NA;
			AD.Add(D);
			AL.Add(a == 0 ? 0.0 : AL.Last() + FVector2D(D - AD[a - 1], Slope.Bed(D, Centre) - Slope.Bed(AD[a - 1], Centre)).Size());
		}
		auto ArcAt = [&](double D)
		{
			const double F = FMath::Clamp((D - From) / (To - From) * NA, 0.0, double(NA));
			const int32 I = FMath::Min(FMath::FloorToInt32(F), NA - 1);
			return FMath::Lerp(AL[I], AL[I + 1], F - I);
		};
		auto DAt = [&](double Len)
		{
			int32 I = 0;
			while (I < NA - 1 && AL[I + 1] < Len) { ++I; }
			const double Span = AL[I + 1] - AL[I];
			return FMath::Lerp(AD[I], AD[I + 1], Span > 1e-12 ? FMath::Clamp((Len - AL[I]) / Span, 0.0, 1.0) : 0.0);
		};
		// Courses are counted from the eave up (the last course is whole at the eave, as a roofer lays them).
		const double Total = AL.Last();
		const double Phase = FMath::Fmod(Total, CourseLength);
		auto Step = [&](double D)
		{
			const double Phi = FMath::Fmod(FMath::Max(ArcAt(D) - Phase + CourseLength, 0.0), CourseLength);
			return Phi < CourseLength - LipRun ? LipRise * Phi / (CourseLength - LipRun) : LipRise * (CourseLength - Phi) / LipRun;
		};

		struct FStation
		{
			double D;
			bool bLip;
		};
		TArray<FStation> Stations;
		Stations.Add({From, false});
		for (int32 m = 1; Phase + m * CourseLength < Total - 0.02; ++m)
		{
			const double At = Phase + m * CourseLength;
			if (At < 0.02) { continue; }
			const double B0 = DAt(At - LipRun), B1 = DAt(At);
			Stations.Add({B0, false});
			Stations.Add({B0, true});
			Stations.Add({B1, true});
			Stations.Add({B1, false});
			for (int32 j = 0; j < NP; ++j)
			{
				if (Hi[j] > B0 && Hi[j] < B1) { Hi[j] = B0; }
				if (Lo[j] > B0 && Lo[j] < B1) { Lo[j] = B1; }
			}
		}
		Stations.Add({To, false});
		TArray<int32> Plain;
		for (int32 k = 0; k < Stations.Num(); ++k)
		{
			if (!Stations[k].bLip && (k == 0 || Stations[k].D > Stations[Plain.Last()].D + 1e-9)) { Plain.Add(k); }
			else if (Stations[k].bLip && k > 0 && Stations[k - 1].bLip) { Plain.Add(k); }
		}

		const FVector D3 = Slope.D3(), S3 = Slope.S3();
		const FVector LipN = (D3 + FVector(0, 0, 0.3)).GetSafeNormal();
		auto DOf = [&](int32 J, int32 K) { return FMath::Clamp(Stations[K].D, Lo[J], Hi[J]); };
		auto PointAt = [&](int32 J, int32 K)
		{
			const double D = DOf(J, K);
			return Slope.At(D, Centre + Shape.P[J].X, Shape.P[J].Y + (Shape.bTop[J] ? Step(D) : 0.0));
		};
		TArray<FVector2D> SegN;
		for (int32 e = 0; e < NP; ++e)
		{
			const FVector2D Dir = Shape.P[(e + 1) % NP] - Shape.P[e];
			SegN.Add(FVector2D(Dir.Y, -Dir.X).GetSafeNormal());
		}
		FMeshData& M = Part.M;
		// Each row its own slice of the tile texture (U across, V down), so no two rows repeat.
		const double RowU = 17.0 * Kit::Hash01(FMath::RoundToInt32(Centre * 100.0), bUpper ? 3 : 7);
		Part.Begin(bUpper ? TEXT("Upper tile row") : TEXT("Pan row"));
		// (Round 11b, Andy: "these grey tiles look too fake": every tile one grey, row after row. Each tile (a course of
		// a row) now its own firing, in the vertex colour the material reads as darkening (VertexTone): reduction-fired
		// clay varies tile to tile, a few run darker, a replaced one now and then paler; and the pans, the channels the
		// rain runs down, carry the dirt and the lichen's dark, so the covers stand out over them as on a real roof.)
		const int32 RowKey = FMath::RoundToInt32(Centre * 100.0) * 2 + (bUpper ? 1 : 0);
		auto CourseTone = [&](int32 Course) -> FColor
		{
			const double H = Kit::Hash01(RowKey * 977 + Course, 11), Odd = Kit::Hash01(RowKey * 977 + Course, 13);
			double Dark = 0.16 * H + (bUpper ? 0.0 : 0.2);
			if (Odd > 0.94) { Dark += 0.18; }        // a tile fired darker
			else if (Odd < 0.03) { Dark -= 0.12; }   // a newer replacement, paler
			const uint8 V = static_cast<uint8>(FMath::Clamp(255.0 * (1.0 - FMath::Clamp(Dark, 0.0, 0.6)), 0.0, 255.0));
			return FColor(V, V, V, 255);
		};
		// (Round 11c: the light in the tiles' own hollows, which the sky light alone leaves too even: the foot of each
		// course, in the overlap under the tile above's edge, darkest and fading up the tile; and a pan's sides, the
		// gutter under the covers' edges, where the sky reaches least. Painted into the tone the material darkens by.)
		double HalfW = 1e-3;
		for (int32 j = 0; j < NP; ++j) { HalfW = FMath::Max(HalfW, FMath::Abs(Shape.P[j].X)); }
		auto Occluded = [&](const FColor& C, int32 J, int32 K) -> FColor
		{
			const double D = DOf(J, K);
			double Phi = FMath::Fmod(FMath::Max(ArcAt(D) - Phase + CourseLength, 0.0), CourseLength) / CourseLength;
			if (Phi > 1.0 - 0.5 * LipRun / CourseLength) { Phi = 0.0; }   // the foot of the step, not the top of the rise
			double Keep = 1.0;
			if (Shape.bTop[J]) { Keep *= 1.0 - 0.28 * FMath::Square(1.0 - FMath::Clamp(Phi, 0.0, 1.0)); }
			if (!bUpper) { Keep *= 1.0 - 0.3 * FMath::Square(FMath::Abs(Shape.P[J].X) / HalfW); }
			const uint8 V = static_cast<uint8>(FMath::Clamp(C.R * Keep, 0.0, 255.0));
			return FColor(V, V, V, 255);
		};
		for (int32 e = 0; e < NP; ++e)
		{
			const int32 J0 = e, J1 = (e + 1) % NP;
			const FVector2D N0 = Shape.bSmooth[J0] ? (SegN[(e + NP - 1) % NP] + SegN[e]).GetSafeNormal() : SegN[e];
			const FVector2D N1 = Shape.bSmooth[J1] ? (SegN[e] + SegN[(e + 1) % NP]).GetSafeNormal() : SegN[e];
			const bool bTopSeg = Shape.bTop[J0] && Shape.bTop[J1];
			auto NormalAt = [&](int32 J, int32 K, const FVector2D& N2)
			{
				if (bTopSeg && Stations[K].bLip) { return LipN; }
				const FVector SN = Slope.Normal(DOf(J, K), Centre + Shape.P[J].X);
				return (S3 * N2.X + SN * N2.Y).GetSafeNormal();
			};
			TArray<int32> Ks;
			if (bTopSeg) { for (int32 k = 0; k < Stations.Num(); ++k) { Ks.Add(k); } }
			else { Ks = Plain; }
			const int32 Base = M.Positions.Num();
			for (const int32 K : Ks)
			{
				M.Vertex(PointAt(J0, K), NormalAt(J0, K, N0), FVector2D(RowU + Shape.P[J0].X, ArcAt(DOf(J0, K))));
				M.Vertex(PointAt(J1, K), NormalAt(J1, K, N1), FVector2D(RowU + Shape.P[J1].X, ArcAt(DOf(J1, K))));
				const FColor Tone = CourseTone((K + 1) / 4);
				M.Paint(M.Positions.Num() - 2, Occluded(Tone, J0, K));
				M.Paint(M.Positions.Num() - 1, Occluded(Tone, J1, K));
			}
			for (int32 k = 0; k + 1 < Ks.Num(); ++k)
			{
				const int32 V = Base + 2 * k;
				M.Quad(V, V + 1, V + 3, V + 2);
			}
		}
		auto Cap = [&](int32 K, bool bEnd)
		{
			FVector N = bEnd ? D3 : -D3;
			for (int32 j = 0; j < NP; ++j)
			{
				const FVector2D& Cut = bEnd ? HiCut[j] : LoCut[j];
				if (!Cut.IsNearlyZero()) { N = FVector(Cut.X, Cut.Y, 0.0).GetSafeNormal(); break; }
			}
			const FVector Across = FVector::CrossProduct(N, Kit::Zenith).GetSafeNormal();
			const FVector P0 = PointAt(0, K);
			TArray<FVector2D> Flat;
			const int32 Base = M.Positions.Num();
			for (int32 j = 0; j < NP; ++j)
			{
				const FVector P = PointAt(j, K);
				Flat.Add(FVector2D(FVector::DotProduct(P - P0, Across), P.Z));
				M.Vertex(P, N, SalonKit::FaceUV(P, N));
			}
			const TArray<int32> Tris = Kit::EarClip(Flat);
			for (int32 t = 0; t + 2 < Tris.Num(); t += 3) { M.Tri(Base + Tris[t], Base + Tris[t + 1], Base + Tris[t + 2]); }
		};
		Cap(0, false);
		Cap(Stations.Num() - 1, true);

		// At the eave: a drip tile under a lower pan; a round end tile on a cover; an edge tile on an upper pan.
		bool bReachesEave = Slope.bOrnaments && DTo >= Slope.To - 1e-6;
		for (int32 j = 0; j < NP && bReachesEave; ++j) { bReachesEave = HiCut[j].IsNearlyZero() && Hi[j] >= To - 1e-9; }
		if (!bReachesEave) { return; }
		const double Tilt = Slope.CrossSlope(Slope.To, Centre);
		const FVector AcrossDir = (S3 + Kit::Zenith * Tilt).GetSafeNormal();
		const FVector AtEave = Slope.At(Slope.To, Centre, 0.0);
		if (Style.Kind == ETiles::He)
		{
			ButterflyEnd(Part, AtEave, AcrossDir, D3, bUpper ? Style.TopHalf : Style.PanHalf, bUpper);
		}
		else if (bUpper)
		{
			const double R = Style.TopHalf + ChenghuaiTune::Num(TEXT("endtile.Over"), 0.010);
			const double T = ChenghuaiTune::Num(TEXT("endtile.Thickness"), 0.022);
			RoundEnd(Part, AtEave + Kit::Zenith * 0.045 + D3 * 0.006, D3, R, T, RowU);
		}
		else
		{
			const double Side = ChenghuaiTune::Num(TEXT("drip.Side"), 0.048), Shoulder = ChenghuaiTune::Num(TEXT("drip.Shoulder"), 0.045);
			const double Point = ChenghuaiTune::Num(TEXT("drip.Point"), 0.10), Thick = ChenghuaiTune::Num(TEXT("drip.Thickness"), 0.013);
			DripEnd(Part, AtEave, AcrossDir, D3, Style.PanHalf + 0.005, Side, Shoulder, Point, Thick, RowU);
		}
	}

	void TileRows(FPart& Part, const FSlope& Slope, double SA, double SB, const FTileStyle& Style, double Offset)
	{
		const double P = Style.Pitch;
		for (int32 k = FMath::FloorToInt32((SA - Offset) / P) - 1; k <= FMath::CeilToInt32((SB - Offset) / P) + 1; ++k)
		{
			const double Base = Offset + k * P;
			// A lower pan centred on k·P, an upper tile over the joint half a pitch on.
			// Only whole rows: the roof's ends (a gable's edge tiles, a hip) cover the margin.
			if (Base - Style.PanHalf >= SA - 0.01 && Base + Style.PanHalf <= SB + 0.01) { TileRow(Part, Slope, Base, false, Style, Slope.From, Slope.To); }
			const double Up = Base + 0.5 * P;
			if (Up - Style.TopHalf >= SA - 0.01 && Up + Style.TopHalf <= SB + 0.01) { TileRow(Part, Slope, Up, true, Style, Slope.From, Slope.To); }
		}
	}
}
